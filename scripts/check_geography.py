"""Audit packaged geography and prepare an unmarked reference SVG for review."""

import argparse
import html
import json
from collections import Counter
from importlib.resources import files
from pathlib import Path

from app.geography.bundle import load_geography
from app.geography.coordinates import LOCAL_TO_WGS, Coordinates, GeographyError, viewport_for
from scripts.demo_fixtures import load_request


def audit():
    bundle = load_geography()
    data = files("app.geography").joinpath("data")
    controls = json.loads(data.joinpath("control-points.json").read_text())["controls"]
    manifest = json.loads(data.joinpath("manifest.json").read_text())
    results = []
    for control in controls:
        point = Coordinates(control["latitude"], control["longitude"])
        result = bundle.resolve_district(point)
        assert result.district == control["district"]
        easting, northing = point.local()
        expected_x, expected_y = control["nativeEastingNorthing"]
        error = ((easting - expected_x) ** 2 + (northing - expected_y) ** 2) ** 0.5
        assert error < 0.001
        results.append(
            {**control, "resolvedDistrict": result.district, "roundTripErrorMeters": error}
        )
    fixture_results = []
    for resource in load_request("full")["dataset"]["resources"]:
        location = resource["location"]
        point = Coordinates(location["latitude"], location["longitude"])
        try:
            result = bundle.validate_location(point, location["district"])
            fixture_results.append(
                {
                    "resourceId": resource["id"],
                    "district": result.district,
                    "status": "matches_source_geometry",
                }
            )
        except GeographyError as error:
            fixture_results.append(
                {
                    "resourceId": resource["id"],
                    "status": "diagnostic",
                    "issue": error.issue.model_dump(),
                }
            )
    return {
        "bundleVersion": bundle.version,
        "districtCount": len(bundle.districts),
        "mapFeatureCount": len(bundle.basemap),
        "mapLayers": dict(Counter(feature.properties["layer"] for feature in bundle.basemap)),
        "lookupCrs": "EPSG:25831",
        "displayCrs": "EPSG:3857",
        "coverageWgs84": manifest["coverageWgs84"],
        "officialControls": results,
        "fictionalFixtureDistrictAudit": fixture_results,
        "sourceTopologyAudit": manifest["topologyAudit"],
        "limitations": (
            "Geometry/numerical checks only; "
            "no real resource coordinates, approval, or field accuracy verified."
        ),
    }


def reference_svg() -> str:
    bundle = load_geography()
    # A city-wide frame, not a service selection or a production map layout.
    points = []
    for district in bundle.districts:
        west, south, east, north = district.geometry.bounds
        points.extend(
            Coordinates(lat, lon)
            for lon, lat in (
                LOCAL_TO_WGS.transform(west, south),
                LOCAL_TO_WGS.transform(east, north),
            )
        )
    view = viewport_for(points, bundle.coverage, width=1600, height=1200)

    def line(coordinates, *, native=False):
        result = []
        for i, position in enumerate(coordinates):
            lon, lat = LOCAL_TO_WGS.transform(*position[:2]) if native else position[:2]
            x, y = view.pixel(Coordinates(lat, lon))
            result.append(f"{'M' if i == 0 else 'L'}{x:.2f},{y:.2f}")
        return " ".join(result)

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1400" '
        'viewBox="0 0 1600 1400" style="font-family:sans-serif">',
        '<rect width="1600" height="1400" fill="white"/>',
        '<text x="20" y="35" font-size="26">'
        "Barcelona — geographic reference; no service locations</text>",
        '<defs><clipPath id="frame"><rect width="1600" height="1200"/></clipPath></defs>',
        '<g transform="translate(0 55)" clip-path="url(#frame)">',
    ]
    for feature in bundle.basemap:
        if feature.geometry.geom_type != "LineString":
            continue
        kind = feature.properties["layer"]
        if kind == "road":
            stroke, width = "#d2d2d2", 0.9
        elif kind == "coastline":
            stroke, width = "#555", 2
        else:
            continue
        parts.append(
            f'<path d="{line(feature.geometry.coords)}" stroke="{stroke}" '
            f'stroke-width="{width}" fill="none"/>'
        )
    for district in bundle.districts:
        polygons = (
            list(district.geometry.geoms)
            if district.geometry.geom_type == "MultiPolygon"
            else [district.geometry]
        )
        for polygon in polygons:
            for ring in [polygon.exterior, *polygon.interiors]:
                parts.append(
                    f'<path d="{line(ring.coords, native=True)}" stroke="#222" '
                    'stroke-width="2" stroke-dasharray="8 4" fill="none"/>'
                )
        for point in district.label_points:
            x, y = view.pixel(point)
            words = district.name.replace("-", "-\n", 1).split("\n")
            for index, text in enumerate(words):
                label = f"{district.code} {text}" if index == 0 else text
                width = len(label) * 12 + 16
                baseline = y + index * 25
                parts.append(
                    f'<rect x="{x - width / 2}" y="{baseline - 20}" width="{width}" '
                    'height="25" fill="white" opacity=".94"/>'
                )
                parts.append(
                    f'<text x="{x}" y="{baseline}" font-size="21" '
                    f'text-anchor="middle">{html.escape(label)}</text>'
                )
    parts.append("</g>")
    parts.append(
        '<text x="20" y="1285" font-size="16">Outlines: official district boundaries. '
        "Labels: official City Council label points. North is up.</text>"
    )
    for i, credit in enumerate(bundle.attribution):
        parts.append(
            f'<text x="20" y="{1315 + i * 25}" font-size="13">{html.escape(credit)}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/geography-audit"))
    args = parser.parse_args()
    report = audit()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    (args.output / "reference-map.svg").write_text(reference_svg())
    print(
        f"Checked {report['districtCount']} districts, {len(report['officialControls'])} official "
        f"controls, and {len(report['fictionalFixtureDistrictAudit'])} fictional locations."
    )
    if any(row["status"] == "diagnostic" for row in report["fictionalFixtureDistrictAudit"]):
        raise SystemExit("Fixture district diagnostics require review; see audit.json.")


if __name__ == "__main__":
    main()
