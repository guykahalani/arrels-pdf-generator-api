"""Pure service-level selection after canonical and mandatory-set validation."""

from dataclasses import dataclass

from app.domain.eligibility import eligible_guide_data
from app.domain.mandatory import validate_mandatory_services
from app.models.dataset import GuideDataset
from app.models.guides import GuideFilters
from app.models.mandatory import MandatoryPolicy
from app.models.public import PublicGuideData


@dataclass(frozen=True)
class GuideSelection:
    data: PublicGuideData

    @property
    def ordinary_service_count(self) -> int:
        return sum(
            service.category != "social_services"
            for resource in self.data.resources
            for service in resource.services
        )

    @property
    def no_ordinary_matches(self) -> bool:
        """Signal the later composition stage to include the no-matches notice."""
        return self.ordinary_service_count == 0


def filter_eligible_data(data: PublicGuideData, filters: GuideFilters) -> GuideSelection:
    """Select from T008 public output; callers must enforce mandatory policy first.

    Categories and types are alternatives within one service criterion. Districts
    form a second criterion. Eligible Social Services bypass both criteria; no
    unrelated services inherit this exemption from their containing resource.
    """
    if not isinstance(data, PublicGuideData):
        raise TypeError("Filtering requires eligible PublicGuideData.")
    if not isinstance(filters, GuideFilters):
        raise TypeError("Filtering requires validated GuideFilters.")

    categories = set(filters.categories)
    types = set(filters.service_types)
    districts = set(filters.districts)
    unrestricted_services = not categories and not types
    resources = []
    for resource in data.resources:
        district_matches = not districts or resource.location.district in districts
        services = tuple(
            service
            for service in resource.services
            if service.category == "social_services"
            or (
                district_matches
                and (
                    unrestricted_services
                    or service.category in categories
                    or not types.isdisjoint(service.types)
                )
            )
        )
        if services:
            # Public objects are immutable. Copy only the selected service tuple;
            # retain approved details and source ordering without changing input.
            resources.append(resource.model_copy(update={"services": services}))
    selected = data.model_copy(update={"resources": tuple(resources)})
    return GuideSelection(data=selected)


def select_guide_data(
    dataset: GuideDataset, filters: GuideFilters, policy: MandatoryPolicy
) -> GuideSelection:
    """Validate the complete server policy, apply eligibility, then select services.

    Input must already satisfy the canonical schema. The mandatory policy is
    explicit server configuration, with no implicit demo or production fallback.
    """
    validate_mandatory_services(dataset, policy)
    return filter_eligible_data(eligible_guide_data(dataset), filters)
