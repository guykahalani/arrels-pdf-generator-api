"""Canonical guide validation and bounded PDF downloads."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from starlette.concurrency import run_in_threadpool

from app.api.json_body import read_guide_json
from app.models.diagnostics import ErrorResponse
from app.models.guides import GuideValidationResponse
from app.services.errors import generation_error
from app.services.prerequisites import prepare_guide_request

router = APIRouter(prefix="/v1/guides", tags=["guides"])
ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Malformed JSON or request framing."},
    413: {
        "model": ErrorResponse,
        "description": "Configured byte/resource/service limit exceeded.",
    },
    415: {"model": ErrorResponse, "description": "Unsupported media type, charset or encoding."},
    422: {
        "model": ErrorResponse,
        "description": "Invalid data or missing generation prerequisites.",
    },
    500: {"model": ErrorResponse, "description": "Unexpected application/rendering failure."},
    503: {
        "model": ErrorResponse,
        "description": "Required server configuration/dependency unavailable.",
    },
}


@router.post("/validate", response_model=GuideValidationResponse, responses=ERROR_RESPONSES)
async def validate_guide(
    request: Request,
    response: Response,
    payload: Annotated[object, Depends(read_guide_json)],
) -> GuideValidationResponse:
    """Check schema, complete mandatory policy, selection and map prerequisites.

    Success does not approve source facts or guarantee browser/template readiness.
    No SVG, HTML or PDF is rendered and no browser is started.
    """
    policy = request.app.state.mandatory_policy
    if policy is None:
        raise generation_error("MANDATORY_POLICY_UNAVAILABLE")
    prepared = await run_in_threadpool(
        prepare_guide_request, payload, policy=policy, limits=request.app.state.guide_input_limits
    )
    response.headers["Cache-Control"] = "no-store"
    resources = prepared.selection.data.resources
    return GuideValidationResponse(
        policyId=policy.policy_id,
        selectedResourceCount=len(resources),
        selectedServiceCount=sum(len(item.services) for item in resources),
        noOrdinaryMatches=prepared.selection.no_ordinary_matches,
    )


@router.post(
    "/pdf",
    response_class=Response,
    responses={
        **ERROR_RESPONSES,
        200: {
            "description": "Complete printable guide as a PDF attachment.",
            "content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}},
            "headers": {
                "Content-Disposition": {
                    "schema": {"type": "string"},
                    "description": 'attachment; filename="arrels-guide.pdf"',
                },
                "Cache-Control": {"schema": {"type": "string", "const": "no-store"}},
            },
        },
    },
)
async def download_guide(
    request: Request,
    payload: Annotated[object, Depends(read_guide_json)],
) -> Response:
    """Generate a full or personalized guide from the supplied canonical snapshot.

    Policy, branding and rendering limits belong to the server. Generation and
    cleanup finish before any PDF response is sent; failures return JSON errors.
    """
    if request.app.state.mandatory_policy is None:
        raise generation_error("MANDATORY_POLICY_UNAVAILABLE")
    generator = request.app.state.pdf_generator
    if generator is None:
        raise generation_error("PDF_BRANDING_UNAVAILABLE")
    data = await run_in_threadpool(generator.generate, payload)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="arrels-guide.pdf"',
            "Cache-Control": "no-store",
        },
    )
