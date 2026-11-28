"""Schema-only validation; eligibility and mandatory policy are separate pipeline steps."""

from pydantic import ValidationError

from app.models.diagnostics import ErrorDetail, ErrorResponse, validation_issues
from app.models.guides import GenerateGuideRequest


class InvalidGuideRequest(ValueError):
    def __init__(self, response: ErrorResponse):
        self.response = response
        super().__init__(response.error.message)


def validate_generation_request(payload: object) -> GenerateGuideRequest:
    try:
        return GenerateGuideRequest.model_validate(payload)
    except ValidationError as error:
        raise InvalidGuideRequest(
            ErrorResponse(
                error=ErrorDetail(
                    code="INVALID_REQUEST",
                    message="Correct the fields identified in issues before requesting a guide.",
                    issues=validation_issues(error),
                )
            )
        ) from None
