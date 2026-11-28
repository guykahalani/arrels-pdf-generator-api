"""Offline OSM/SVG → Chromium PDF feasibility experiment with fictional inputs."""

import argparse
import base64
import gzip
import hashlib
import html
import json
import math
import os
import platform
import re
import subprocess
import sys
import unicodedata
from importlib.metadata import version
from pathlib import Path
from string import Template
from time import perf_counter

from app.domain.validation import validate_generation_request
from scripts.demo_fixtures import load_catalog, load_request

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(__file__).resolve().parent / "assets"
WIDTH, HEIGHT = 1400, 1100
ATTRIBUTION = "© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright"


def project(lon: float, lat: float) -> tuple[float, float]:
    """WGS84 → EPSG:3857, with x=longitude and northing increasing northwards."""
    return 6378137 * math.radians(lon), 6378137 * math.log(
        math.tan(math.pi / 4 + math.radians(lat) / 2)
    )


def snapshot() -> dict:
    manifest = json.loads((ASSETS / "sources.json").read_text())
    for name, expected in manifest["sha256"].items():
        if hashlib.sha256((ASSETS / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Map/font asset checksum mismatch: {name}")
    data = json.loads(gzip.decompress((ASSETS / "barcelona-osm.json.gz").read_bytes()))
    if data.get("remark") or not data.get("elements"):
        raise ValueError("Incomplete map extract")
    return data


def selected_resources(scenario_id: str) -> list[dict]:
    """Read T005's authored oracle; do not implement future eligibility/filtering here."""
    case = next(item for item in load_catalog()["scenarios"] if item["id"] == scenario_id)
    if case["expected"]["outcome"] != "selection":
        raise ValueError("Only explicit successful fixture scenarios can be rendered")
    request = load_request(scenario_id)
    validate_generation_request(request)
    selected = case["expected"]["serviceIdsByResource"]
    resources = []
    for resource in request["dataset"]["resources"]:
        if resource["id"] in selected:
            resources.append(
                {
                    **resource,
                    "services": [
                        service
                        for service in resource["services"]
                        if service["id"] in selected[resource["id"]]
                    ],
                }
            )
    return sorted(resources, key=lambda resource: resource["id"])


def map_svg(resources: list[dict], data: dict, monochrome: bool) -> tuple[str, dict]:
    points = [project(r["location"]["longitude"], r["location"]["latitude"]) for r in resources]
    xs, ys = zip(*points, strict=True)
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    span_y = max(max(ys) - min(ys), 1500) * 1.16
    span_x = max(max(xs) - min(xs), 1500) * 1.16
    span_y = max(span_y, span_x * HEIGHT / WIDTH)
    span_x = span_y * WIDTH / HEIGHT
    left, bottom = cx - span_x / 2, cy - span_y / 2
    coverage = json.loads((ASSETS / "sources.json").read_text())["osm"]["bboxSouthWestNorthEast"]
    west, south = project(coverage[1], coverage[0])
    east, north = project(coverage[3], coverage[2])
    if left < west or bottom < south or left + span_x > east or bottom + span_y > north:
        raise ValueError(
            "Required map bounds exceed the prepared extract; expand the asset explicitly"
        )

    def pixel(lon, lat):
        x, y = project(lon, lat)
        return (x - left) / span_x * WIDTH, HEIGHT - (y - bottom) / span_y * HEIGHT

    def path(geometry):
        pts = [pixel(p["lon"], p["lat"]) for p in geometry if p and "lon" in p and "lat" in p]
        return " ".join(f"{'M' if i == 0 else 'L'}{x:.3f},{y:.3f}" for i, (x, y) in enumerate(pts))

    layers = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
        'role="img" aria-label="Mapa geográfico de prueba de Barcelona">',
        '<defs><clipPath id="map-clip"><rect width="1400" height="1100"/></clipPath></defs>',
        '<rect width="1400" height="1100" fill="white"/><g clip-path="url(#map-clip)">',
    ]
    label_candidates = {}
    way_count = 0
    for element in data["elements"]:
        tags, geometry = element.get("tags", {}), element.get("geometry", [])
        if element["type"] != "way" or not geometry:
            continue
        d = path(geometry)
        if tags.get("leisure") == "park":
            layers.append(
                f'<path d="{d}" fill="{"#ededed" if monochrome else "#e7efe8"}" stroke="none"/>'
            )
        elif tags.get("natural") == "coastline":
            layers.append(
                f'<path d="{d}" fill="none" stroke="{"#555" if monochrome else "#376774"}" '
                'stroke-width="3"/>'
            )
        elif "highway" in tags:
            way_count += 1
            major = tags["highway"] in ("motorway", "trunk", "primary", "secondary", "tertiary")
            stroke, width = ("#9a9a9a", 2.3) if major else ("#d5d5d5", 1.1)
            layers.append(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}"/>')
            if major and tags.get("name"):
                middle = geometry[len(geometry) // 2]
                px, py = pixel(middle["lon"], middle["lat"])
                score = (px - WIDTH / 2) ** 2 + (py - HEIGHT / 2) ** 2
                if 100 < px < WIDTH - 100 and 60 < py < HEIGHT - 60:
                    old = label_candidates.get(tags["name"])
                    if old is None or score < old[0]:
                        label_candidates[tags["name"]] = (score, px, py)
    labels = []
    for name, (_, px, py) in sorted(label_candidates.items(), key=lambda pair: pair[1][0]):
        if len(labels) >= 10:
            break
        box = (px - 8, py - 25, px + len(name) * 11 + 8, py + 8)
        if all(
            box[2] < old[0] or old[2] < box[0] or box[3] < old[1] or old[3] < box[1]
            for old in labels
        ):
            layers.append(
                f'<text x="{px:.2f}" y="{py:.2f}" font-size="19" fill="#555" '
                ">"
                f"{html.escape(name)}</text>"
            )
            labels.append(box)

    controls = []
    control_features = {}
    for element in data["elements"]:
        name = element.get("tags", {}).get("name")
        if name not in (
            "Plaça de Catalunya",
            "Sagrada Família",
            "Plaça d'Espanya",
            "Parc de la Ciutadella",
            "Arc de Triomf",
        ):
            continue
        bounds = element.get("bounds", {})
        area = (bounds.get("maxlon", 0) - bounds.get("minlon", 0)) * (
            bounds.get("maxlat", 0) - bounds.get("minlat", 0)
        )
        old = control_features.get(name)
        if old is None or area > old[0]:
            control_features[name] = (area, element)
    for _, element in control_features.values():
        name = element["tags"]["name"]
        if "lon" in element:
            lon, lat = element["lon"], element["lat"]
        elif element.get("bounds"):
            bounds = element["bounds"]
            lon, lat = (
                (bounds["minlon"] + bounds["maxlon"]) / 2,
                (bounds["minlat"] + bounds["maxlat"]) / 2,
            )
        else:
            continue
        px, py = pixel(lon, lat)
        controls.append(
            {
                "osmType": element["type"],
                "osmId": element["id"],
                "name": name,
                "longitude": lon,
                "latitude": lat,
                "x": px,
                "y": py,
            }
        )
        if 30 < px < WIDTH - 30 and 30 < py < HEIGHT - 30:
            layers.append(
                f'<path d="M{px - 7},{py}h14 M{px},{py - 7}v14" stroke="#111" stroke-width="2"/>'
            )
            layers.append(
                f'<text x="{px + 12:.2f}" y="{py - 10:.2f}" font-size="22" fill="#111" '
                ">"
                f"{html.escape(name)}</text>"
            )

    markers, placed = [], []
    anchors = [pixel(r["location"]["longitude"], r["location"]["latitude"]) for r in resources]
    anchor_layers, badge_layers = [], []
    for index, resource in enumerate(resources, 1):
        location = resource["location"]
        x, y = pixel(location["longitude"], location["latitude"])
        badge = None
        for radius in (0, 50, 90, 130, 170):
            for angle in range(0, 360, 30):
                bx, by = (
                    x + radius * math.cos(math.radians(angle)),
                    y + radius * math.sin(math.radians(angle)),
                )
                if (
                    24 < bx < WIDTH - 24
                    and 24 < by < HEIGHT - 24
                    and all(math.hypot(bx - px, by - py) > 46 for px, py in placed)
                    and all(
                        j == index - 1 or math.hypot(bx - ax, by - ay) > 26
                        for j, (ax, ay) in enumerate(anchors)
                    )
                ):
                    badge = bx, by
                    break
            if badge:
                break
        if badge is None:
            raise ValueError("Marker collision cannot be resolved in this prototype")
        bx, by = badge
        placed.append(badge)
        anchor_layers.append(
            f'<line x1="{x:.3f}" y1="{y:.3f}" x2="{bx:.3f}" y2="{by:.3f}" '
            'stroke="#111" stroke-width="2"/>'
            f'<circle cx="{x:.3f}" cy="{y:.3f}" r="4" fill="#111"/>'
        )
        badge_layers.append(
            f'<circle cx="{bx:.3f}" cy="{by:.3f}" r="20" fill="white" '
            f'stroke="{"#111" if monochrome else "#853a36"}" stroke-width="3"/>'
            f'<text x="{bx:.3f}" y="{by + 9:.3f}" text-anchor="middle" '
            f'fill="#111" font-size="26" font-weight="700">{index}</text>'
        )
        markers.append(
            {
                "resourceId": resource["id"],
                "number": index,
                "longitude": location["longitude"],
                "latitude": location["latitude"],
                "anchorX": x,
                "anchorY": y,
                "badgeX": bx,
                "badgeY": by,
            }
        )
    layers += (
        anchor_layers
        + badge_layers
        + [
            '</g><rect x="1" y="1" width="1398" height="1098" fill="none" stroke="#999"/>',
            '<text x="32" y="44" font-size="24">N</text>'
            '<path d="M70,55V20 M63,30L70,20L77,30" fill="none" stroke="#111" stroke-width="3"/>'
            "</svg>",
        ]
    )
    return "".join(layers), {
        "crs": "EPSG:3857",
        "roads": way_count,
        "mapBoundsMeters": [left, bottom, left + span_x, bottom + span_y],
        "markers": markers,
        "controlPoints": controls,
    }


def document(resources: list[dict], svg: str, scenario: str, monochrome: bool) -> str:
    font = base64.b64encode((ASSETS / "NotoSans-Regular.ttf").read_bytes()).decode()
    bold_font = base64.b64encode((ASSETS / "NotoSans-Bold.ttf").read_bytes()).decode()
    entries = []
    for index, resource in enumerate(resources, 1):
        services = []
        for service in resource["services"]:
            details = [service["schedule"], service.get("accessConditions", "")]
            for key in ("appointment", "women", "pets"):
                value = service.get(key) or {}
                details += [
                    value.get("instructions", ""),
                    value.get("details", ""),
                    value.get("schedule", ""),
                ]
            details.append(service.get("observations", ""))
            body = "".join(f"<p>{html.escape(text)}</p>" for text in details if text)
            services.append(
                f'<div class="service"><h3>{html.escape(service["category"])} · '
                f"{html.escape(', '.join(service['types']))}</h3>{body}</div>"
            )
        entries.append(
            f"<section><h2>{index}. {html.escape(resource['name'])}</h2>"
            f"<p>{html.escape(resource['location']['address'])} · "
            f"{html.escape(resource['location']['district'])}</p>"
            f"{''.join(services)}</section>"
        )
    return Template((ASSETS.parent / "prototype.html").read_text()).substitute(
        font=font,
        bold_font=bold_font,
        accent="#222" if monochrome else "#853a36",
        scenario=html.escape(scenario),
        svg=svg,
        attribution=html.escape(ATTRIBUTION),
        resource_count=len(resources),
        entries="".join(entries),
    )


def inspect_pdf(path: Path, resources: list[dict]) -> dict:
    from pypdf import PdfReader

    reader = PdfReader(path)
    text = "\n".join(page.extract_text() for page in reader.pages)
    fonts = []
    for page in reader.pages:
        assert abs(float(page.mediabox.width) - 595.28) < 1
        assert abs(float(page.mediabox.height) - 841.89) < 1
        for font in page.get("/Resources", {}).get("/Font", {}).values():
            font = font.get_object()
            for descendant in font.get("/DescendantFonts", [font]):
                descendant = descendant.get_object()
                descriptor = descendant.get("/FontDescriptor")
                embedded = False
                if descriptor:
                    descriptor = descriptor.get_object()
                    embedded = any(
                        key in descriptor for key in ("/FontFile", "/FontFile2", "/FontFile3")
                    )
                fonts.append({"name": str(descendant.get("/BaseFont")), "embedded": embedded})
            assert font.get("/ToUnicode"), "Missing Unicode text mapping"
    assert fonts and all(font["embedded"] for font in fonts), "Unembedded font"
    # Margin counters may appear between text continued onto another page.
    body_text = re.sub(r"(?m)^\s*\d+\s*/\s*\d+\s*$", "", text)
    compact = re.sub(r"\s+", "", unicodedata.normalize("NFKC", body_text))
    assert "FINDELDIRECTORIOFICTICIO" in compact
    assert "openstreetmap.org/copyright" in text
    for resource in resources:
        assert re.sub(r"\s+", "", resource["name"]) in compact
        for service in resource["services"]:
            for field in ("schedule", "accessConditions", "observations"):
                expected = service.get(field)
                if expected:
                    expected = re.sub(r"\s+", "", unicodedata.normalize("NFKC", expected))
                    assert expected in compact, f"Missing service text: {resource['id']}/{field}"
    if any(
        service.get("observations", "").endswith(
            "FIN DEL TEXTO FICTICIO — CONSERVAR ESTA ÚLTIMA LÍNEA."
        )
        for resource in resources
        for service in resource["services"]
    ):
        assert (
            re.sub(r"\s+", "", "FIN DEL TEXTO FICTICIO — CONSERVAR ESTA ÚLTIMA LÍNEA.") in compact
        )
    xobjects = reader.pages[0]["/Resources"].get("/XObject", {})
    map_images = sum(value.get_object().get("/Subtype") == "/Image" for value in xobjects.values())
    assert map_images == 0, "Map page unexpectedly contains raster images"
    return {
        "pages": len(reader.pages),
        "bytes": path.stat().st_size,
        "selectableCharacters": len(text),
        "allFontsEmbedded": True,
        "allFontsHaveUnicodeMappings": True,
        "allSelectedServiceTextPresent": True,
        "mapPageRasterImageObjects": map_images,
        "fontNames": sorted({font["name"] for font in fonts}),
        "a4Portrait": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/map-pdf-spike")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".cache/ms-playwright"))
    from playwright.sync_api import sync_playwright
    from pyproj import Transformer

    weasy = subprocess.run(
        [sys.executable, "-m", "weasyprint", "--info"], capture_output=True, text=True
    )
    data = snapshot()
    report = {
        "scope": "T006 experiment; selections read from T005 oracle, not domain implementation",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "packages": {
            name: version(name) for name in ("playwright", "weasyprint", "pypdf", "pyproj")
        },
        "weasyPrintProbe": {
            "exitCode": weasy.returncode,
            "output": next(
                (
                    line.split(": dlopen")[0]
                    for line in weasy.stderr.splitlines()
                    if line.startswith("OSError:")
                ),
                weasy.stdout.strip(),
            ),
        },
        "cases": [],
    }
    with sync_playwright() as playwright:
        started = perf_counter()
        browser = playwright.chromium.launch()
        report["browser"] = browser.version
        report["browserStartupSeconds"] = round(perf_counter() - started, 4)
        context = browser.new_context(offline=True)
        network_requests = []
        context.route(
            "**/*", lambda route: (network_requests.append(route.request.url), route.abort())
        )
        for scenario, mono in (("personalized", False), ("personalized", True), ("full", True)):
            started = perf_counter()
            resources = selected_resources(scenario)
            svg, map_report = map_svg(resources, data, mono)
            transformer = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
            control_errors = []
            for point in map_report["markers"] + map_report["controlPoints"]:
                actual = project(point["longitude"], point["latitude"])
                expected = transformer.transform(point["longitude"], point["latitude"])
                control_errors.append(math.dist(actual, expected))
            assert control_errors and max(control_errors) < 0.001
            assert len(map_report["controlPoints"]) >= 2, "Missing real landmark control points"
            map_report["maxIndependentProjectionErrorMeters"] = max(control_errors)
            name = scenario + ("-monochrome" if mono else "-color")
            page = context.new_page()
            page.set_content(document(resources, svg, scenario, mono), wait_until="load")
            page.evaluate("document.fonts.ready")
            assert page.evaluate(
                "Array.from(document.fonts).every(font => font.status === 'loaded')"
            )
            page.emulate_media(media="print")
            pdf = args.output / f"{name}.pdf"
            page.pdf(path=pdf, prefer_css_page_size=True, print_background=True)
            seconds = perf_counter() - started
            page.locator("svg").screenshot(path=args.output / f"{name}-map.png", scale="css")
            page.close()
            result = {
                "name": name,
                "scenario": scenario,
                "monochrome": mono,
                "resourceCount": len(resources),
                "serviceCount": sum(len(resource["services"]) for resource in resources),
                "generationSecondsBrowserReused": round(seconds, 4),
                **inspect_pdf(pdf, resources),
                "map": map_report,
            }
            report["cases"].append(result)
            print(f"{name}: {result['pages']} A4 pages, {seconds:.3f}s, all fonts embedded")
        report["networkRequestsDuringRendering"] = network_requests
        assert not network_requests, "Rendering attempted external requests"
        browser.close()
    (args.output / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
