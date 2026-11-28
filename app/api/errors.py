"""One safe JSON envelope for transport, application and unexpected HTTP errors."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from app.models.diagnostics import Diagnostic, ErrorDetail, ErrorResponse
from app.services.errors import GenerationErrorKind, GuideGenerationError

GENERATION_STATUS = {
    GenerationErrorKind.INVALID_INPUT: 422,
    GenerationErrorKind.LIMIT: 413,
    GenerationErrorKind.CAPACITY: 503,
    GenerationErrorKind.TIMEOUT: 503,
    GenerationErrorKind.DEPENDENCY: 503,
    GenerationErrorKind.RENDERING: 500,
}


class HttpRequestError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status = status
        self.response = ErrorResponse(error=ErrorDetail(code=code, message=message))
        super().__init__(message)


def error_response(status, response, headers=None):
    return JSONResponse(
        status_code=status,
        content=response.model_dump(mode="json"),
        headers={"Cache-Control": "no-store", **(headers or {})},
    )


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(HttpRequestError)
    async def transport_error(request: Request, error: HttpRequestError):
        return error_response(error.status, error.response)

    @app.exception_handler(GuideGenerationError)
    async def generation_error(request: Request, error: GuideGenerationError):
        return error_response(GENERATION_STATUS[error.kind], error.response)

    @app.exception_handler(RequestValidationError)
    async def fastapi_validation_error(request: Request, error: RequestValidationError):
        if any(item["type"] == "json_invalid" for item in error.errors()):
            response = ErrorResponse(
                error=ErrorDetail(code="MALFORMED_JSON", message="Supply one valid JSON document.")
            )
            return error_response(400, response)
        issues = []
        for item in error.errors():
            location = item["loc"]
            if location and location[0] == "body":
                location = location[1:]
            path = "".join(
                "/" + str(part).replace("~", "~0").replace("/", "~1") for part in location
            )
            issues.append(
                Diagnostic(
                    field=path,
                    code="INVALID_FIELD",
                    message="Use the type and constraints defined in the API schema.",
                )
            )
        response = ErrorResponse(
            error=ErrorDetail(
                code="INVALID_REQUEST",
                message="Correct the identified request fields.",
                issues=issues,
            )
        )
        return error_response(422, response)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException):
        code, message = {
            404: ("NOT_FOUND", "The requested endpoint does not exist."),
            405: ("METHOD_NOT_ALLOWED", "Use a method supported by this endpoint."),
        }.get(error.status_code, ("HTTP_ERROR", "The request could not be processed."))
        response = ErrorResponse(error=ErrorDetail(code=code, message=message))
        return error_response(error.status_code, response, error.headers)

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, error: Exception):
        response = ErrorResponse(
            error=ErrorDetail(
                code="INTERNAL_ERROR",
                message="An unexpected error prevented processing the request.",
            )
        )
        return error_response(500, response)
