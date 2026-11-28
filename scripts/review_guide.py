"""Review integrated fictional T014 guides, including actual Chromium page breaks."""

import argparse
import json
import os
from pathlib import Path

from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.domain.composition import compose_guide
from app.domain.filtering import select_guide_data
from app.domain.validation import validate_generation_request
from app.rendering.template import DEMO_BRANDING, render_guide_html
from scripts.demo_fixtures import load_request
from scripts.review_maps import ROOT, review_document
from scripts.review_template import compact

CASES = ("personalized", "full", "no-matches", "long-content", "crowded", "unbroken")


def guide_document(case, color):
    if case != "unbroken":
        return review_document(case, color)
    raw = load_request("personalized")
    raw["options"] = {"colorMode": color}
    resource = next(item for item in raw["dataset"]["resources"] if item["id"] == "demo-a")
    service = next(item for item in resource["services"] if item["id"] == "shower")
    service["observations"] = (
        "INICIO FICTICIO " + "TEXTOLARGOFICTICIO" * 600 + " FIN FICTICIO SIN RECORTAR"
    )
    request = validate_generation_request(raw)
    reference = review_document("personalized", color)
    return compose_guide(
        select_guide_data(request.dataset, request.filters, DEMO_MANDATORY_POLICY),
        request.filters,
        request.options,
        clock=lambda: reference.generated_at,
    )


def inspect_pdf(path, details, document):
    from pypdf import PdfReader

    reader = PdfReader(path)
    page_bodies, full_pages, maps, fonts = [], [], {}, set()
    headers_seen = set()
    for index, pdf_page in enumerate(reader.pages, start=1):
        text = pdf_page.extract_text()
        full_pages.append(compact(text))
        expected = f"Página {index} de {len(reader.pages)}"
        if compact(expected) not in compact(text):
            raise ValueError(f"Incorrect page numbering: {index}")
        if "DATOSFICTICIOS" not in compact(text):
            raise ValueError(f"Missing demonstration notice: {index}")
        if (
            abs(float(pdf_page.mediabox.width) - 595.28) > 1
            or abs(float(pdf_page.mediabox.height) - 841.89) > 1
        ):
            raise ValueError("Non-A4 page")
        lines = text.splitlines()
        # Strip only exact running margin text, not matching phrases in source paragraphs.
        margins = {
            compact("DATOS FICTICIOS — SOLO PARA PRUEBAS"),
            compact("Guía de recursos · Barcelona"),
            compact(expected),
            compact("DATOS FICTICIOS — SOLO PARA PRUEBAS Guía de recursos · Barcelona"),
        }
        body_lines = [line for line in lines if compact(line) not in margins]
        body = compact("\n".join(body_lines))
        if not body:
            raise ValueError(f"Empty content page: {index}")
        for heading in details["sectionHeadings"]:
            if body.endswith(compact(heading)):
                raise ValueError(f"Orphan section heading on page {index}")
        for header in details["entryHeaders"]:
            key = compact(header)
            if body.endswith(key):
                raise ValueError(f"Orphan resource heading on page {index}")
            # Repeated table headers interrupt a long source paragraph in extraction.
            # Only remove an exact leading header already seen on an earlier page.
            if key in headers_seen and body.startswith(key):
                body = body[len(key) :]
            if key in compact("\n".join(body_lines)):
                headers_seen.add(key)
        page_bodies.append(body)
        for panel in details["panels"]:
            if compact(panel["caption"]) in compact(text):
                if panel["id"] in maps:
                    raise ValueError("A map panel split across printed pages")
                maps[panel["id"]] = index
                if compact(panel["lastLine"]) not in compact(text):
                    raise ValueError("Clipped map footer")
        if pdf_page.images:
            raise ValueError("Maps must remain vector output")
        for ref in pdf_page["/Resources"]["/Font"].values():
            font = ref.get_object()
            if not font.get("/ToUnicode"):
                raise ValueError("Font lacks Unicode mapping")
            if font.get("/Subtype") == "/Type3":
                if not font.get("/CharProcs") or not all(
                    p.get_object().get_data() for p in font["/CharProcs"].values()
                ):
                    raise ValueError("Missing embedded glyph programs")
                fonts.add(str(font["/FontDescriptor"]["/FontName"]))
                continue
            for descendant in font.get("/DescendantFonts", [font]):
                descendant = descendant.get_object()
                descriptor = descendant["/FontDescriptor"]
                if not any(
                    key in descriptor and descriptor[key].get_data()
                    for key in ("/FontFile", "/FontFile2", "/FontFile3")
                ):
                    raise ValueError("Missing embedded font")
                fonts.add(str(descendant["/BaseFont"]))
    body = "".join(page_bodies)
    missing = [value[:100] for value in details["sourceText"] if compact(value) not in body]
    if missing:
        raise ValueError(f"Source text missing from PDF: {missing}")
    if len(maps) != len(details["panels"]):
        raise ValueError("An included map is absent")
    for entry in details["shortEntries"]:
        if not any(all(compact(value) in text for value in entry) for text in full_pages):
            raise ValueError("A short resource entry was split across printed pages")
    for panel in details["panels"]:
        chunks = []
        reader.pages[maps[panel["id"]] - 1].extract_text(
            visitor_text=lambda text, *_, chunks=chunks: chunks.append(text.strip())
        )
        for number in panel["numbers"]:
            if str(number) not in chunks:
                raise ValueError("Map marker number absent from its printed panel")
    return {
        "pages": len(reader.pages),
        "mapPages": maps,
        "allSourceDetailsPresent": True,
        "shortEntriesKeptTogether": len(details["shortEntries"]),
        "embeddedFonts": sorted(fonts),
        "rasterImages": 0,
        "pageNumbersVerified": True,
    }


def browser_review(browser, source, document, output, stem):
    context = browser.new_context(offline=True, viewport={"width": 760, "height": 1100})
    requests = []

    def reject(route):
        requests.append(route.request.url)
        route.abort()

    context.route("**/*", reject)
    try:
        page = context.new_page()
        page.emulate_media(media="print")
        page.set_content(source, wait_until="load")
        layout = page.evaluate("window.arrelsPrintReady")
        details = page.evaluate("""() => ({
            sourceText: [...document.querySelectorAll('.source')].map(el => el.textContent),
            sectionHeadings: [...document.querySelectorAll('.service-section > h2')]
                .map(el => el.textContent),
            entryHeaders: [...document.querySelectorAll('thead')].map(el => el.textContent),
            shortEntries: [...document.querySelectorAll('.resource-entry:not(.splittable)')]
                .map(el => [...el.querySelectorAll('.source')].map(n => n.textContent)),
            panels: [...document.querySelectorAll('.atlas-panel')].map(el => ({
                id: el.id, caption: el.querySelector('figcaption').textContent,
                lastLine: [...el.querySelectorAll('svg text')].at(-1).textContent,
                numbers: [...el.querySelectorAll('[data-map-number]')]
                    .map(n => Number(n.dataset.mapNumber)),
                width: el.querySelector('svg').getBoundingClientRect().width,
            })),
            overflow: [...document.querySelectorAll(
                    '.resource-entry, td, .detail, h1, h2, h3, h4, .atlas-panel')]
                .filter(el => el.scrollWidth > el.clientWidth + 1)
                .map(el => el.textContent.slice(0, 60)),
            fontSize: getComputedStyle(document.body).fontSize,
        })""")
        if details["overflow"]:
            raise ValueError(f"Horizontal overflow: {details['overflow']}")
        if any(abs(panel["width"] - 180 * 96 / 25.4) > 1 for panel in details["panels"]):
            raise ValueError("Map width was changed")
        path = output / f"{stem}.pdf"
        page.pdf(path=str(path), print_background=True, prefer_css_page_size=True)
        report = inspect_pdf(path, details, document)
        page.emulate_media(media="screen")
        page.screenshot(path=str(output / f"{stem}.png"))
        if requests:
            raise ValueError("Integrated guide attempted network access")
        return {
            **report,
            "layout": layout,
            "networkRequests": requests,
            "fontSize": details["fontSize"],
            "horizontalOverflow": details["overflow"],
        }
    finally:
        context.close()


def layout_failure_probes(browser, source):
    results = []
    for code, marker, replacement in (
        ("MAP_PRINT_OVERFLOW", "<figcaption>", '<figcaption style="height:300mm">'),
        (
            "PRINT_HEADER_TOO_TALL",
            'class="entry-context"',
            'class="entry-context" style="height:100mm"',
        ),
    ):
        context = browser.new_context(offline=True)
        context.route("**/*", lambda route: route.abort())
        try:
            page = context.new_page()
            page.emulate_media(media="print")
            page.set_content(source.replace(marker, replacement, 1))
            try:
                page.evaluate("window.arrelsPrintReady")
            except Exception as error:
                if code not in str(error):
                    raise
            else:
                raise ValueError(f"Expected an explicit {code} failure")
            results.append({"code": code, "rejectedBeforePdfExport": True})
        finally:
            context.close()
    return results


def export(args, browser=None):
    reports = []
    for case in args.case or CASES:
        for color in ("monochrome", "color"):
            document = guide_document(case, color)
            source = render_guide_html(document, branding=DEMO_BRANDING)
            stem = f"{case}-{color}"
            (args.output / f"{stem}.html").write_text(source, encoding="utf-8")
            report = {
                "case": case,
                "colorMode": color,
                "fictional": True,
                "locations": len(document.locations),
            }
            if browser:
                report["pdfReview"] = browser_review(browser, source, document, args.output, stem)
                if args.check_layout_failures:
                    report["layoutFailureProbes"] = layout_failure_probes(browser, source)
            reports.append(report)
            print(
                f"Exported {stem}" + (f": {report['pdfReview']['pages']} pages" if browser else ""),
                flush=True,
            )
    (args.output / "report.json").write_text(
        json.dumps(reports, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/t014-guide"))
    parser.add_argument("--case", action="append", choices=CASES)
    parser.add_argument(
        "--check-layout-failures",
        action="store_true",
        help="Also probe oversized map panels and resource headings (requires --pdf).",
    )
    parser.add_argument(
        "--pdf", action="store_true", help="Use the existing optional T006 browser/PDF tools."
    )
    args = parser.parse_args()
    if args.check_layout_failures and not args.pdf:
        parser.error("--check-layout-failures requires --pdf")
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
