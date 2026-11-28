"""Safe diagnostics: expose field paths and instructions, never rejected cell values."""

from typing import Annotated, Literal

from pydantic import Field, ValidationError

from app.models.base import ContractModel, Text


class Diagnostic(ContractModel):
    # RFC 6901 JSON pointer; empty string means the document root.
    field: Annotated[str, Field(pattern=r"^(?:/(?:[^~]|~[01])*)?$")]
    code: Text
    message: Text
    severity: Literal["error", "warning"] = "error"
    source_row: Annotated[int, Field(ge=2)] | None = None
    source_column: Annotated[str, Field(pattern=r"^[A-Z]+$")] | None = None


class ErrorDetail(ContractModel):
    code: Text
    message: Text
    issues: list[Diagnostic] = Field(default_factory=list)


class ErrorResponse(ContractModel):
    error: ErrorDetail


def validation_issues(error: ValidationError) -> list[Diagnostic]:
    """Convert Pydantic failures without leaking input, exception context, or raw messages."""
    issues = []
    for item in error.errors(include_input=False, include_context=False, include_url=False):
        kind = item["type"]
        code, message = {
            "missing": ("REQUIRED_FIELD", "Supply this required field."),
            "extra_forbidden": ("UNKNOWN_FIELD", "Remove this unsupported field."),
            "literal_error": ("UNKNOWN_VALUE", "Choose a supported value listed in the schema."),
            "string_pattern_mismatch": ("INVALID_FORMAT", "Use the format defined in the schema."),
            "greater_than_equal": (
                "OUT_OF_RANGE",
                "Use a value within the schema's numeric bounds.",
            ),
            "less_than_equal": ("OUT_OF_RANGE", "Use a value within the schema's numeric bounds."),
            "blank_text": ("BLANK_TEXT", "Supply nonblank text without changing approved wording."),
            "duplicate_value": ("DUPLICATE_VALUE", "Use a unique ID or selection in this scope."),
            "type_category_mismatch": (
                "TYPE_CATEGORY_MISMATCH",
                "Choose a type belonging to the service category.",
            ),
            "invalid_http_url": ("INVALID_URL", "Supply an HTTP(S) URL without credentials."),
            "invalid_email": ("INVALID_EMAIL", "Supply a valid email address."),
            "invalid_timestamp": ("INVALID_TIMESTAMP", "Supply a valid timezone-aware timestamp."),
        }.get(
            kind, ("INVALID_FIELD", "Use the type and constraints defined in schema version 1.0.")
        )
        path = "".join(
            "/" + str(part).replace("~", "~0").replace("/", "~1") for part in item["loc"]
        )
        issues.append(Diagnostic(field=path, code=code, message=message))
    return issues
