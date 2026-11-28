"""Safe worker classification independent of the optional browser execution checks."""

import pytest

from app.geography.coordinates import GeographyError
from app.rendering import pdf_worker
from app.rendering.template import DEMO_BRANDING, GuideLayoutError
from app.services.errors import generation_error
from scripts.review_maps import review_document


@pytest.mark.parametrize(
    "failure,code",
    [
        (
            GeographyError("DISTRICT_MISMATCH", "District and verified coordinate disagree."),
            "INVALID_GEOGRAPHY",
        ),
        (
            GeographyError("GEOGRAPHY_ASSET_UNAVAILABLE", "Restore bundled geography."),
            "GEOGRAPHY_ASSET_UNAVAILABLE",
        ),
        (
            GuideLayoutError("DOCUMENT_MAP_MISMATCH", "Review document numbering."),
            "DOCUMENT_LAYOUT_FAILED",
        ),
        (generation_error("PDF_TIMEOUT"), "PDF_TIMEOUT"),
        (OSError("PRIVATE_STORAGE_PATH"), "PDF_STORAGE_UNAVAILABLE"),
        (RuntimeError("PRIVATE_EXCEPTION_SENTINEL"), "PDF_RENDER_FAILED"),
    ],
)
def test_worker_does_not_expose_raw_render_exceptions_or_partial_pdf(
    tmp_path, monkeypatch, failure, code
):
    def fail(*args):
        raise failure

    monkeypatch.setattr(pdf_worker, "render_document", fail)
    result = pdf_worker.run(
        tmp_path,
        {
            "document": review_document("personalized", "monochrome").model_dump_json(),
            "branding": DEMO_BRANDING.model_dump_json(),
            "max_pdf_bytes": 100_000,
            "browser_timeout_ms": 1000,
        },
    )
    assert result["code"] == code
    assert "PRIVATE_" not in str(result)
    assert not (tmp_path / "guide.pdf").exists()


def test_missing_template_assets_are_classified_without_private_filenames(monkeypatch):
    def missing(*args, **kwargs):
        raise FileNotFoundError("PRIVATE_FONT_FILENAME")

    monkeypatch.setattr(pdf_worker, "render_guide_html", missing)
    with pytest.raises(Exception) as caught:
        pdf_worker.render_document(
            review_document("personalized", "monochrome"), DEMO_BRANDING, 100_000, 1000
        )
    assert caught.value.response.error.code == "TEMPLATE_ASSET_UNAVAILABLE"
    assert "PRIVATE_FONT_FILENAME" not in str(caught.value)
