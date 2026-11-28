"""Safe typed generation errors; HTTP status mapping is deliberately separate."""

from enum import StrEnum

from app.models.diagnostics import Diagnostic, ErrorDetail, ErrorResponse


class GenerationErrorKind(StrEnum):
    INVALID_INPUT = "invalid_input"
    LIMIT = "limit"
    CAPACITY = "capacity"
    TIMEOUT = "timeout"
    DEPENDENCY = "dependency"
    RENDERING = "rendering"


ERRORS = {
    "GUIDE_INPUT_TOO_LARGE": (
        GenerationErrorKind.LIMIT,
        "The request exceeds configured resource or service count limits.",
    ),
    "MANDATORY_POLICY_UNAVAILABLE": (
        GenerationErrorKind.DEPENDENCY,
        "Select an explicit server mandatory-service policy "
        "before validating or generating guides.",
    ),
    "PDF_TIMEOUT": (GenerationErrorKind.TIMEOUT, "PDF rendering exceeded the configured deadline."),
    "PDF_BRANDING_UNAVAILABLE": (
        GenerationErrorKind.DEPENDENCY,
        "Select explicit server guide branding before generating PDFs.",
    ),
    "PDF_CAPACITY_EXCEEDED": (
        GenerationErrorKind.CAPACITY,
        "All PDF rendering slots are in use; retry later.",
    ),
    "PDF_INPUT_TOO_LARGE": (
        GenerationErrorKind.LIMIT,
        "The composed document exceeds the configured rendering input limit.",
    ),
    "PDF_OUTPUT_TOO_LARGE": (
        GenerationErrorKind.LIMIT,
        "The PDF exceeds the configured output limit.",
    ),
    "PDF_DEPENDENCY_UNAVAILABLE": (
        GenerationErrorKind.DEPENDENCY,
        "The PDF renderer or its browser dependencies are unavailable.",
    ),
    "PDF_STORAGE_UNAVAILABLE": (
        GenerationErrorKind.DEPENDENCY,
        "Private temporary rendering storage is unavailable.",
    ),
    "PDF_CLEANUP_FAILED": (
        GenerationErrorKind.DEPENDENCY,
        "Renderer cleanup failed; this generator is unavailable until replaced.",
    ),
    "GEOGRAPHY_ASSET_UNAVAILABLE": (
        GenerationErrorKind.DEPENDENCY,
        "Required bundled geography is unavailable.",
    ),
    "TEMPLATE_ASSET_UNAVAILABLE": (
        GenerationErrorKind.DEPENDENCY,
        "Required bundled template or font assets are unavailable.",
    ),
    "INVALID_GEOGRAPHY": (
        GenerationErrorKind.INVALID_INPUT,
        "Correct the location issues before generating a guide.",
    ),
    "DOCUMENT_LAYOUT_FAILED": (
        GenerationErrorKind.RENDERING,
        "The document cannot be printed with the required map and layout.",
    ),
    "PDF_ASSET_LOAD_BLOCKED": (
        GenerationErrorKind.RENDERING,
        "Rendering attempted to load an uncontrolled asset.",
    ),
    "PDF_OUTPUT_INVALID": (
        GenerationErrorKind.RENDERING,
        "The renderer did not return a complete PDF.",
    ),
    "PDF_RENDER_FAILED": (
        GenerationErrorKind.RENDERING,
        "PDF rendering failed; no guide was returned.",
    ),
}


class GuideGenerationError(Exception):
    def __init__(self, kind: GenerationErrorKind, response: ErrorResponse):
        self.kind = kind
        self.response = response
        super().__init__(response.error.message)


def generation_error(code: str, issues: list[Diagnostic] | None = None) -> GuideGenerationError:
    kind, message = ERRORS[code]
    return GuideGenerationError(
        kind,
        ErrorResponse(
            error=ErrorDetail(
                code=code,
                message=message,
                issues=issues or [],
            )
        ),
    )
