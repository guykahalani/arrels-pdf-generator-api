"""Export fictional T012 maps; optionally inspect actual A4 output using the T006 browser."""

import argparse
import base64
import html
import json
import os
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.domain.composition import compose_guide
from app.domain.filtering import select_guide_data
from app.domain.validation import validate_generation_request
from app.rendering.maps import render_guide_maps
from scripts.demo_fixtures import load_request

ROOT = Path(__file__).resolve().parents[1]
CASES = ("personalized", "full", "no-matches", "crowded")


def review_document(case, color):
    raw = load_request("full" if case == "crowded" else case)
    raw["options"] = {"colorMode": color}
    if case == "crowded":
        # A separate synthetic stress input. Keep the checked-in fixtures unchanged.
        # Twelve ordinary locations share the exact same point; others stay nearby.
        ordinary = [
            r
            for r in raw["dataset"]["resources"]
            if r["id"] not in {"demo-sis", "demo-saier", "demo-cuesb"}
        ]
        for index, resource in enumerate(ordinary):
            resource["location"].update(
                {
                    "latitude": 41.38,
                    "longitude": 2.173 + (0 if index < 12 else index * 0.00001),
                    "district": "ciutat_vella",
                }
            )
    request = validate_generation_request(raw)
    return compose_guide(
        select_guide_data(request.dataset, request.filters, DEMO_MANDATORY_POLICY),
        request.filters,
        request.options,
        clock=lambda: datetime(2026, 11, 28, 12, tzinfo=UTC),
    )


def review_html(atlas, case, color):
    fonts = ROOT / "experiments/map_pdf/assets"
    styles = []
    for weight, name in ((400, "Regular"), (700, "Bold")):
        data = base64.b64encode((fonts / f"NotoSans-{name}.ttf").read_bytes()).decode()
        styles.append(
            f"@font-face {{font-family:'Noto Sans';font-weight:{weight};"
            f"src:url(data:font/ttf;base64,{data}) format('truetype');}}"
        )
    sections = "".join(
        f"<section><p>DATOS FICTICIOS — SOLO PARA PRUEBAS · {html.escape(case)} · "
        f"{html.escape(color)}</p>{panel.svg}</section>"
        for panel in atlas.panels
    )
    return (
        '<!doctype html><html lang="es"><meta charset="utf-8">'
        "<title>T012 — revisión de mapas ficticios</title><style>"
        + "".join(styles)
        + "@page {size:A4; margin:12mm;} body {margin:0; font-family:'Noto Sans',sans-serif;}"
        "section {width:180mm; break-after:page; margin:0 0 8mm;}"
        "section:last-child {break-after:auto;} p {font-size:9pt; margin:0 0 3mm;}"
        "svg {display:block;} @media print {section {margin:0;}}"
        "</style><body>" + sections + "</body></html>"
    )


def browser_review(browser, atlas, case, color, output):
    from pypdf import PdfReader

    context = browser.new_context(offline=True, viewport={"width": 850, "height": 1200})
    requests = []

    def reject(route):
        requests.append(route.request.url)
        route.abort()

    context.route("**/*", reject)
    page = context.new_page()
    page.set_content(review_html(atlas, case, color), wait_until="load")
    page.evaluate("document.fonts.ready")
    overflow = page.evaluate("""() => [...document.querySelectorAll('svg text')].flatMap(el => {
        const root = el.ownerSVGElement, b = el.getBBox(), v = root.viewBox.baseVal;
        const matrix = root.getCTM().inverse().multiply(el.getCTM());
        const a = new DOMPoint(b.x, b.y).matrixTransform(matrix);
        const z = new DOMPoint(b.x + b.width, b.y + b.height).matrixTransform(matrix);
        return a.x < -.5 || a.y < -.5 || z.x > v.width + .5 || z.y > v.height + .5
            ? [el.textContent] : [];
    })""")
    if overflow:
        raise ValueError(f"Clipped map labels in {case}: {overflow}")
    stem = f"{case}-{color}"
    pdf = output / f"{stem}.pdf"
    page.pdf(path=str(pdf), print_background=True, prefer_css_page_size=True)
    reader = PdfReader(pdf)
    if len(reader.pages) != len(atlas.panels):
        raise ValueError(f"A map overflowed its A4 review sheet: {case}")
    # These are map-only review sheets, not the future T013/T014 guide template.
    font_names = set()
    for index, panel in enumerate(atlas.panels):
        pdf_page = reader.pages[index]
        if (
            abs(float(pdf_page.mediabox.width) - 595.28) > 1
            or abs(float(pdf_page.mediabox.height) - 841.89) > 1
        ):
            raise ValueError("Map review output is not A4")
        for reference in pdf_page["/Resources"]["/Font"].values():
            font = reference.get_object()
            if not font.get("/ToUnicode"):
                raise ValueError("Map font has no Unicode text mapping")
            if font.get("/Subtype") == "/Type3":
                # Chromium uses embedded PDF glyph programs for stroked text halos.
                programs = font.get("/CharProcs")
                if not programs or not all(
                    ref.get_object().get_data() for ref in programs.values()
                ):
                    raise ValueError("Map Type3 font has no embedded glyph programs")
                font_names.add(str(font["/FontDescriptor"]["/FontName"]))
                continue
            for descendant in font.get("/DescendantFonts", [font]):
                descendant = descendant.get_object()
                descriptor = descendant["/FontDescriptor"]
                if not any(key in descriptor for key in ("/FontFile", "/FontFile2", "/FontFile3")):
                    raise ValueError("Map font is not embedded")
                font_names.add(str(descendant["/BaseFont"]))
        text = pdf_page.extract_text()
        for marker in panel.markers:
            if str(marker.number) not in text:
                raise ValueError("A map number is absent from selectable PDF text")
        if pdf_page.images:
            raise ValueError("Map output unexpectedly contains raster images")
    for index in range(min(2, len(atlas.panels))):
        page.locator("section").nth(index).screenshot(
            path=str(output / f"{stem}-{atlas.panels[index].id}.png")
        )
    context.close()
    if requests:
        raise ValueError("Map review attempted network access")
    return {
        "pdf": pdf.name,
        "pages": len(reader.pages),
        "networkRequests": requests,
        "clippedText": overflow,
        "rasterImages": 0,
        "embeddedFonts": sorted(font_names),
    }


def export(args, browser=None):
    reports = []
    for case in args.case or CASES:
        for color in ("monochrome", "color"):
            atlas = render_guide_maps(review_document(case, color))
            for panel in atlas.panels:
                (args.output / f"{case}-{color}-{panel.id}.svg").write_text(
                    panel.svg, encoding="utf-8"
                )
            report = {
                "case": case,
                "colorMode": color,
                "fictional": True,
                "printWidthMm": atlas.print_width_mm,
                "references": [asdict(ref) for ref in atlas.references],
                "panels": [
                    {
                        "id": panel.id,
                        "kind": panel.kind,
                        "boundsWgs84": asdict(panel.viewport.bounds),
                        "markers": [asdict(marker) for marker in panel.markers],
                    }
                    for panel in atlas.panels
                ],
            }
            if browser:
                report["browserReview"] = browser_review(browser, atlas, case, color, args.output)
            reports.append(report)
            print(
                f"{case}/{color}: {len(atlas.references)} locations, {len(atlas.panels)} maps",
                flush=True,
            )
    (args.output / "report.json").write_text(
        json.dumps(reports, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/t012-maps"))
    parser.add_argument("--case", action="append", choices=CASES)
    parser.add_argument(
        "--pdf", action="store_true", help="Use the optional T006 Playwright/PDF tools."
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.pdf:
        from playwright.sync_api import sync_playwright

        os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".cache/ms-playwright"))
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                export(args, browser)
            finally:
                browser.close()
    else:
        export(args)


if __name__ == "__main__":
    main()
