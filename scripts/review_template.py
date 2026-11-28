"""Export fictional T013 template reviews, with an explicit map placeholder."""

import argparse
import json
import os
import re
import unicodedata
from pathlib import Path

from app.rendering.template import DEMO_BRANDING, render_guide_template
from scripts.review_maps import ROOT, review_document


def compact(value):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", value))


def pdf_review(browser, source, output, stem):
    from pypdf import PdfReader

    context = browser.new_context(offline=True, viewport={"width": 690, "height": 1100})
    requests = []

    def reject(route):
        requests.append(route.request.url)
        route.abort()

    context.route("**/*", reject)
    try:
        page = context.new_page()
        page.set_content(source, wait_until="load")
        page.evaluate("document.fonts.ready")
        page.emulate_media(media="print")
        details = page.evaluate("""() => ({
            sourceText: [...document.querySelectorAll('.source')].map(el => el.textContent),
            fontSize: getComputedStyle(document.body).fontSize,
            overflow: [...document.querySelectorAll('.resource-entry, .detail, h1, h2, h3, h4')]
                .filter(el => el.scrollWidth > el.clientWidth + 1)
                .map(el => el.textContent.slice(0, 80))
        })""")
        if details["overflow"]:
            raise ValueError(f"Horizontal overflow: {details['overflow']}")
        pdf = output / f"{stem}.pdf"
        page.pdf(path=str(pdf), print_background=True, prefer_css_page_size=True)
        reader = PdfReader(pdf)
        body_text = []
        for pdf_page in reader.pages:
            lines = pdf_page.extract_text().splitlines()
            # Remove only the first, exact running notice; source paragraphs can
            # legitimately contain the same phrase followed by more information.
            if lines and compact(lines[0]) == compact("DATOS FICTICIOS — SOLO PARA PRUEBAS"):
                lines = lines[1:]
            body_text.append("\n".join(lines))
        text = compact("\n".join(body_text))
        if any(compact(value) not in text for value in details["sourceText"]):
            raise ValueError("A source detail is absent from the review PDF")
        font_names = set()
        for pdf_page in reader.pages:
            if (
                abs(float(pdf_page.mediabox.width) - 595.28) > 1
                or abs(float(pdf_page.mediabox.height) - 841.89) > 1
            ):
                raise ValueError("Template review is not A4")
            if "DATOSFICTICIOS" not in compact(pdf_page.extract_text()):
                raise ValueError("A review page lacks its fictional-data notice")
            for reference in pdf_page["/Resources"]["/Font"].values():
                font = reference.get_object()
                if not font.get("/ToUnicode"):
                    raise ValueError("Missing Unicode text mapping")
                for descendant in font.get("/DescendantFonts", [font]):
                    descendant = descendant.get_object()
                    descriptor = descendant["/FontDescriptor"]
                    if not any(
                        key in descriptor and descriptor[key].get_data()
                        for key in ("/FontFile", "/FontFile2", "/FontFile3")
                    ):
                        raise ValueError("Unembedded font")
                    font_names.add(str(descendant["/BaseFont"]))
        page.emulate_media(media="screen")
        page.screenshot(path=str(output / f"{stem}.png"), full_page=False)
        if requests:
            raise ValueError("Template review attempted network access")
        return {
            "pages": len(reader.pages),
            "networkRequests": requests,
            "embeddedFonts": sorted(font_names),
            "fontSize": details["fontSize"],
            "horizontalOverflow": details["overflow"],
            "allSourceDetailsPresent": True,
        }
    finally:
        context.close()


def export(args, browser=None):
    reports = []
    for case in args.case or ["personalized", "full", "no-matches", "long-content"]:
        for color in ["monochrome", "color"]:
            document = review_document(case, color)
            source = render_guide_template(document, branding=DEMO_BRANDING)
            stem = f"{case}-{color}-template"
            (args.output / f"{stem}.html").write_text(source, encoding="utf-8")
            report = {
                "case": case,
                "colorMode": color,
                "templateOnly": True,
                "mapIntegrated": False,
                "fictional": True,
            }
            if browser:
                report["pdfReview"] = pdf_review(browser, source, args.output, stem)
            reports.append(report)
            print(f"Exported {stem}", flush=True)
    (args.output / "report.json").write_text(
        json.dumps(reports, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/t013-template"))
    parser.add_argument(
        "--case", action="append", choices=["personalized", "full", "no-matches", "long-content"]
    )
    parser.add_argument(
        "--pdf", action="store_true", help="Use the optional T006 Chromium/PDF tools."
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
