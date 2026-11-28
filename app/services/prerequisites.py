"""Shared generation prerequisites, including map planning but no document rendering."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.domain.composition import compose_guide
from app.domain.filtering import GuideSelection, select_guide_data
from app.domain.mandatory import MissingSocialServices
from app.domain.validation import InvalidGuideRequest, validate_generation_request
from app.geography.coordinates import GeographyError
from app.models.diagnostics import Diagnostic
from app.models.document import GuideDocument
from app.models.guides import GenerateGuideRequest
from app.models.mandatory import MandatoryPolicy
from app.rendering.maps import plan_guide_maps
from app.services.errors import GenerationErrorKind, GuideGenerationError, generation_error


class GuideInputLimits(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid")
    max_resources: Annotated[int, Field(ge=1)] = 200
    max_services: Annotated[int, Field(ge=1)] = 1000


@dataclass(frozen=True)
class PreparedGuide:
    request: GenerateGuideRequest
    selection: GuideSelection
    document: GuideDocument


def canonical_location_issues(error, document, request):
    resources = {item.id: i for i, item in enumerate(request.dataset.resources)}
    for issue in error.response.error.issues:
        if issue.code == "GEOGRAPHY_ASSET_UNAVAILABLE":
            issue.field = ""
            continue
        if issue.field in {"/location", "/locations"}:
            issue.field = "/dataset/resources"
            continue
        parts = issue.field.split("/")
        if len(parts) > 2 and parts[1] == "locations" and parts[2].isdigit():
            index = int(parts[2])
            if index < len(document.locations):
                resource = resources[document.locations[index].resource_id]
                issue.field = f"/dataset/resources/{resource}" + "/".join(["", *parts[3:]])


def _check_input_counts(payload, limits):
    if isinstance(payload, GenerateGuideRequest):
        resources = payload.dataset.resources
    elif isinstance(payload, dict) and isinstance(payload.get("dataset"), dict):
        resources = payload["dataset"].get("resources")
    else:
        return
    if not isinstance(resources, list):
        return  # Structural validation supplies the field/type diagnostics.
    issues = []
    if len(resources) > limits.max_resources:
        issues.append(
            Diagnostic(
                field="/dataset/resources",
                code="RESOURCE_LIMIT_EXCEEDED",
                message=f"The configured per-request resource limit is {limits.max_resources}.",
            )
        )
    else:
        if isinstance(payload, GenerateGuideRequest):
            count = sum(len(item.services) for item in resources)
        else:
            count = sum(
                len(item["services"])
                for item in resources
                if isinstance(item, dict) and isinstance(item.get("services"), list)
            )
        if count > limits.max_services:
            issues.append(
                Diagnostic(
                    field="/dataset/resources",
                    code="SERVICE_LIMIT_EXCEEDED",
                    message=f"The configured per-request service limit is {limits.max_services}.",
                )
            )
    if issues:
        raise generation_error("GUIDE_INPUT_TOO_LARGE", issues)


def prepare_guide_request(
    payload: object,
    *,
    policy: MandatoryPolicy,
    limits: GuideInputLimits,
    clock: Callable[[], datetime] | None = None,
) -> PreparedGuide:
    """Enforce the same prerequisites for validation and generation; no browser work."""
    _check_input_counts(payload, limits)
    try:
        request = validate_generation_request(payload)
        selection = select_guide_data(request.dataset, request.filters, policy)
    except (InvalidGuideRequest, MissingSocialServices) as error:
        raise GuideGenerationError(GenerationErrorKind.INVALID_INPUT, error.response) from None
    document = compose_guide(
        selection,
        request.filters,
        request.options,
        **({"clock": clock} if clock is not None else {}),
    )
    try:
        plan_guide_maps(document)
    except GeographyError as error:
        code = (
            "GEOGRAPHY_ASSET_UNAVAILABLE"
            if error.issue.code == "GEOGRAPHY_ASSET_UNAVAILABLE"
            else "INVALID_GEOGRAPHY"
        )
        failure = generation_error(code, [error.issue])
        canonical_location_issues(failure, document, request)
        raise failure from None
    return PreparedGuide(request, selection, document)
