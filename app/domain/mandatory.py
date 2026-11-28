"""Check the complete configured Social Services set before selection or rendering."""

from app.domain.eligibility import is_resource_eligible, is_service_eligible
from app.models.dataset import GuideDataset
from app.models.diagnostics import Diagnostic, ErrorDetail, ErrorResponse
from app.models.mandatory import MandatoryPair, MandatoryPolicy


class MissingSocialServices(ValueError):
    def __init__(
        self,
        response: ErrorResponse,
        missing_pairs: tuple[MandatoryPair, ...],
        invalid_pairs: tuple[MandatoryPair, ...],
    ):
        self.response = response
        self.missing_pairs = missing_pairs
        self.invalid_pairs = invalid_pairs
        super().__init__(response.error.message)


def validate_mandatory_services(dataset: GuideDataset, policy: MandatoryPolicy) -> None:
    """Raise safe, actionable diagnostics for every absent or invalid required pair.

    Both arguments must already be validated. The policy is supplied by trusted
    server configuration, never the generation request. Checks use canonical
    records so unpublished and referral-only records remain distinguishable
    from missing records. No data is fetched, changed, or approved here.
    """
    if not isinstance(dataset, GuideDataset):
        raise TypeError("Mandatory validation requires a validated canonical GuideDataset.")
    if not isinstance(policy, MandatoryPolicy):
        raise TypeError("Mandatory validation requires a validated server MandatoryPolicy.")

    resources = {resource.id: (index, resource) for index, resource in enumerate(dataset.resources)}
    issues = []
    missing = []
    invalid = []
    for pair in policy.required_pairs:
        # Only trusted policy IDs enter messages; supplied record values never do.
        identity = f"Required pair ({pair.resource_id}, {pair.service_id})"

        def issue(field: str, code: str, instruction: str, *, identity: str = identity) -> None:
            issues.append(Diagnostic(field=field, code=code, message=f"{identity}: {instruction}"))

        match = resources.get(pair.resource_id)
        if match is None:
            missing.append(pair)
            issue(
                "/dataset/resources",
                "MISSING_MANDATORY_RESOURCE",
                "Supply the approved resource and required service in this snapshot.",
            )
            continue
        resource_index, resource = match
        resource_path = f"/dataset/resources/{resource_index}"
        service_match = next(
            (
                (index, service)
                for index, service in enumerate(resource.services)
                if service.id == pair.service_id
            ),
            None,
        )
        if service_match is None:
            missing.append(pair)
            issue(
                f"{resource_path}/services",
                "MISSING_MANDATORY_SERVICE",
                "Supply the approved required service under its configured resource.",
            )
            continue

        service_index, service = service_match
        service_path = f"{resource_path}/services/{service_index}"
        first_issue = len(issues)
        if not is_resource_eligible(resource):
            if resource.active is not True:
                issue(
                    f"{resource_path}/active",
                    "INACTIVE_MANDATORY_RESOURCE",
                    "Supply an approved active resource; eligibility cannot be waived.",
                )
            if resource.publication_status != "published":
                issue(
                    f"{resource_path}/publicationStatus",
                    "UNPUBLISHED_MANDATORY_RESOURCE",
                    "Supply a published resource from the trusted approval workflow.",
                )
        if not is_service_eligible(service):
            if service.active is not True:
                issue(
                    f"{service_path}/active",
                    "INACTIVE_MANDATORY_SERVICE",
                    "Supply an approved active service; eligibility cannot be waived.",
                )
            if service.publication_status != "published":
                issue(
                    f"{service_path}/publicationStatus",
                    "UNPUBLISHED_MANDATORY_SERVICE",
                    "Supply a published service from the trusted approval workflow.",
                )
            if service.direct_access is not True:
                issue(
                    f"{service_path}/directAccess",
                    "MANDATORY_DIRECT_ACCESS_REQUIRED",
                    "Resolve direct access through the trusted approval workflow; do not infer it.",
                )
        if service.category != "social_services":
            issue(
                f"{service_path}/category",
                "MANDATORY_CATEGORY_MISMATCH",
                "Supply the configured Social Services record, with category social_services.",
            )

        for field in policy.required_resource_fields:
            value = resource
            for attribute in field.split("."):
                value = getattr(value, attribute)
            if value is None or (isinstance(value, str) and not value.strip()):
                issue(
                    f"{resource_path}/{field.replace('.', '/')}",
                    "MANDATORY_PUBLIC_FIELD_REQUIRED",
                    "Supply this required approved public detail without inventing content.",
                )
        for field in policy.required_service_fields:
            attribute = "access_conditions" if field == "accessConditions" else field
            value = getattr(service, attribute)
            if value is None or (isinstance(value, str) and not value.strip()):
                issue(
                    f"{service_path}/{field}",
                    "MANDATORY_PUBLIC_FIELD_REQUIRED",
                    "Supply this required approved public detail without inventing content.",
                )
        if len(issues) > first_issue:
            invalid.append(pair)

    if issues:
        raise MissingSocialServices(
            ErrorResponse(
                error=ErrorDetail(
                    code="MISSING_SOCIAL_SERVICES",
                    message="Supply the complete eligible Social Services set required by "
                    f"server policy {policy.policy_id}; correct the issues before generation.",
                    issues=issues,
                )
            ),
            missing_pairs=tuple(missing),
            invalid_pairs=tuple(invalid),
        )
