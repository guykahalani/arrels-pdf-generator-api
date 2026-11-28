"""Private renderer process. Only safe status and a complete PDF leave this worker."""

import json
import os
import sys
from pathlib import Path

from app.geography.coordinates import GeographyError
from app.models.document import GuideDocument
from app.rendering.template import GuideBranding, GuideLayoutError, render_guide_html
from app.services.errors import GuideGenerationError, generation_error


def render_document(document, branding, maximum, timeout_ms):
    try:
        from playwright.sync_api import Error, TimeoutError, sync_playwright
    except ImportError:
        raise generation_error("PDF_DEPENDENCY_UNAVAILABLE") from None
    try:
        source = render_guide_html(document, branding=branding)
    except OSError:
        raise generation_error("TEMPLATE_ASSET_UNAVAILABLE") from None
    blocked = 0

    def reject(route):
        nonlocal blocked
        blocked += 1
        route.abort()

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(timeout=timeout_ms)
        except Error:
            raise generation_error("PDF_DEPENDENCY_UNAVAILABLE") from None
        try:
            context = browser.new_context(offline=True, service_workers="block")
            context.route("**/*", reject)
            page = context.new_page()
            page.set_default_timeout(timeout_ms)
            page.emulate_media(media="print")
            page.set_content(source, wait_until="load", timeout=timeout_ms)
            layout = page.evaluate("window.arrelsPrintReady")
            complete = page.evaluate("""() => ({
                ready: document.documentElement.dataset.printReady === 'true',
                markers: document.querySelectorAll('[data-map-number]').length,
                entries: document.querySelectorAll('.resource-entry').length,
                fonts: [...document.fonts].every(font => font.status === 'loaded'),
            })""")
            if (
                not isinstance(layout, dict)
                or not complete["ready"]
                or not complete["fonts"]
                or complete["markers"] != len(document.locations)
                or complete["entries"] != sum(len(section.entries) for section in document.sections)
            ):
                raise generation_error("DOCUMENT_LAYOUT_FAILED")
            data = page.pdf(print_background=True, prefer_css_page_size=True)
            if blocked:
                raise generation_error("PDF_ASSET_LOAD_BLOCKED")
            if len(data) > maximum:
                raise generation_error("PDF_OUTPUT_TOO_LARGE")
            return data
        except TimeoutError:
            raise generation_error("PDF_TIMEOUT") from None
        except Error as error:
            if "MAP_PRINT_OVERFLOW" in str(error) or "PRINT_HEADER_TOO_TALL" in str(error):
                raise generation_error("DOCUMENT_LAYOUT_FAILED") from None
            raise generation_error("PDF_RENDER_FAILED") from None
        finally:
            browser.close()


def run(directory: Path, envelope):
    try:
        document = GuideDocument.model_validate_json(envelope["document"])
        branding = GuideBranding.model_validate_json(envelope["branding"])
        data = render_document(
            document, branding, envelope["max_pdf_bytes"], envelope["browser_timeout_ms"]
        )
        (directory / "guide.pdf").write_bytes(data)
        return {"ok": True}
    except GeographyError as error:
        code = (
            "GEOGRAPHY_ASSET_UNAVAILABLE"
            if error.issue.code == "GEOGRAPHY_ASSET_UNAVAILABLE"
            else "INVALID_GEOGRAPHY"
        )
        failure = generation_error(code, [error.issue])
    except GuideLayoutError as error:
        failure = generation_error("DOCUMENT_LAYOUT_FAILED", [error.issue])
    except GuideGenerationError as error:
        failure = error
    except OSError:
        failure = generation_error("PDF_STORAGE_UNAVAILABLE")
    except Exception:
        failure = generation_error("PDF_RENDER_FAILED")
    return {
        "code": failure.response.error.code,
        "issues": [issue.model_dump() for issue in failure.response.error.issues],
    }


def main():
    os.umask(0o077)
    directory = Path(sys.argv[1])
    try:
        status = run(directory, json.load(sys.stdin))
    except Exception:
        status = {"code": "PDF_RENDER_FAILED"}
    (directory / "status.json").write_text(json.dumps(status), encoding="utf-8")


if __name__ == "__main__":
    main()
