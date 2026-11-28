"""Independent selection oracles and filter algebra at individual service level."""

import copy
import itertools

import pytest
from pydantic import ValidationError

from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.domain.eligibility import eligible_guide_data
from app.domain.filtering import filter_eligible_data, select_guide_data
from app.domain.mandatory import MissingSocialServices
from app.domain.validation import InvalidGuideRequest, validate_generation_request
from app.models.guides import GuideFilters
from scripts.demo_fixtures import load_catalog, load_request


def select(request):
    return select_guide_data(request.dataset, request.filters, DEMO_MANDATORY_POLICY)


def inventory(data):
    return {
        resource.id: [service.id for service in resource.services] for resource in data.resources
    }


@pytest.mark.parametrize("scenario", load_catalog()["scenarios"], ids=lambda case: case["id"])
def test_all_independent_fixture_outcomes(scenario):
    payload = load_request(scenario["id"])
    original = copy.deepcopy(payload)
    expected = scenario["expected"]
    if not expected["schemaValid"]:
        with pytest.raises(InvalidGuideRequest):
            validate_generation_request(payload)
        return
    request = validate_generation_request(payload)
    if expected["outcome"] == "domain-error":
        with pytest.raises(MissingSocialServices) as caught:
            select(request)
        assert caught.value.response.error.code == expected["errorCode"]
    else:
        result = select(request)
        assert inventory(result.data) == expected["serviceIdsByResource"]
        assert result.no_ordinary_matches is expected["noMatchingServicesNotice"]
        assert result.ordinary_service_count == sum(
            service.category != "social_services"
            for resource in result.data.resources
            for service in resource.services
        )
    assert payload == original


@pytest.mark.parametrize(
    "category_matches,type_matches,district_matches,social",
    list(itertools.product([False, True], repeat=4)),
)
def test_category_or_type_and_district_with_social_service_exemption(
    category_matches, type_matches, district_matches, social
):
    request = validate_generation_request(load_request("full"))
    resource = request.dataset.resources[0 if social else 3]
    # First ordinary service is the fictional shower in Ciutat Vella.
    resource.services = resource.services[:1]
    request.dataset.resources = [resource]
    service = resource.services[0]
    filters = GuideFilters(
        categories=[service.category if category_matches else "other"],
        serviceTypes=[service.types[0] if type_matches else "snack"],
        districts=[resource.location.district if district_matches else "gracia"],
    )
    result = filter_eligible_data(eligible_guide_data(request.dataset), filters)
    assert bool(result.data.resources) is (
        social or ((category_matches or type_matches) and district_matches)
    )


@pytest.mark.parametrize(
    "filters,expected",
    [
        ({}, {"demo-a": ["shower", "lunch", "luggage"]}),
        (
            {"categories": [], "serviceTypes": [], "districts": []},
            {"demo-a": ["shower", "lunch", "luggage"]},
        ),
        ({"categories": ["hygiene"]}, {"demo-a": ["shower"]}),
        ({"serviceTypes": ["shower"]}, {"demo-a": ["shower"]}),
        ({"categories": ["food", "storage"]}, {"demo-a": ["lunch", "luggage"]}),
        ({"serviceTypes": ["shower", "luggage"]}, {"demo-a": ["shower", "luggage"]}),
        ({"districts": ["eixample", "ciutat_vella"]}, {"demo-a": ["shower", "lunch", "luggage"]}),
        ({"districts": ["eixample"]}, {}),
        ({"categories": ["hygiene"], "serviceTypes": ["lunch"]}, {"demo-a": ["shower", "lunch"]}),
    ],
)
def test_empty_dimensions_and_multiple_values(filters, expected):
    request = validate_generation_request(load_request("full"))
    request.dataset.resources = [request.dataset.resources[3]]
    result = filter_eligible_data(
        eligible_guide_data(request.dataset), GuideFilters.model_validate(filters)
    )
    assert inventory(result.data) == expected


def test_social_exemption_is_per_service_and_includes_additional_social_services():
    request = validate_generation_request(load_request("mixed-eligibility"))
    resource = request.dataset.resources[0]
    extra = copy.deepcopy(resource.services[0])
    extra.id = "additional-social"
    resource.services.append(extra)
    restricted = copy.deepcopy(extra)
    restricted.id = "referral-social"
    restricted.direct_access = False
    resource.services.append(restricted)
    result = select(request)
    assert inventory(result.data)["demo-sis"] == ["social-sis", "additional-social"]
    assert "unrelated-shower" not in inventory(result.data)["demo-sis"]
    assert result.ordinary_service_count == 4


def test_no_ordinary_matches_uses_ordinary_count_even_with_mandatory_services_present():
    request = validate_generation_request(load_request("no-matches"))
    result = select(request)
    assert len(result.data.resources) == 3
    assert result.no_ordinary_matches is True
    assert result.ordinary_service_count == 0
    request.dataset.resources = request.dataset.resources[:3]
    request.filters = GuideFilters()
    assert select(request).no_ordinary_matches is True


def test_filters_cannot_hide_invalid_or_missing_mandatory_services():
    request = validate_generation_request(load_request("invalid-mandatory"))
    request.filters = GuideFilters(serviceTypes=["shower"], districts=["gracia"])
    with pytest.raises(MissingSocialServices) as caught:
        select(request)
    assert len(caught.value.invalid_pairs) == 3
    request.dataset.resources.clear()
    with pytest.raises(MissingSocialServices) as caught:
        select(request)
    assert len(caught.value.missing_pairs) == 3


def test_selection_preserves_details_order_and_source_models():
    request = validate_generation_request(load_request("long-content"))
    canonical_before = request.model_dump_json()
    public = eligible_guide_data(request.dataset)
    public_before = public.model_dump_json()
    result = filter_eligible_data(public, request.filters)
    selected = next(resource for resource in result.data.resources if resource.id == "demo-03")
    source = next(resource for resource in public.resources if resource.id == selected.id)
    original_service = next(service for service in source.services if service.id == "legal-long")
    assert selected.services == (original_service,)
    assert len(original_service.observations) > 5000
    assert original_service.observations.endswith(
        "FIN DEL TEXTO FICTICIO — CONSERVAR ESTA ÚLTIMA LÍNEA."
    )
    assert selected.location == source.location
    assert selected.public_contact == source.public_contact
    assert result.data.language == public.language
    assert result.data.source_updated_at == public.source_updated_at
    assert public.model_dump_json() == public_before
    assert request.model_dump_json() == canonical_before
    with pytest.raises(ValidationError):
        selected.services[0].schedule = "changed"


def test_secondary_service_type_matches_and_filter_order_does_not_change_source_order():
    request = validate_generation_request(load_request("full"))
    request.filters = GuideFilters(serviceTypes=["snack"])
    result = select(request)
    assert "service-1" in inventory(result.data)["demo-03"]
    request = validate_generation_request(load_request("personalized"))
    original = select(request)
    request.filters.service_types.reverse()
    request.filters.districts.reverse()
    assert select(request) == original
    assert [resource.id for resource in original.data.resources] == [
        "demo-sis",
        "demo-saier",
        "demo-cuesb",
        "demo-a",
        "demo-c",
    ]


def test_low_level_filter_requires_public_projection_and_validated_filters():
    request = validate_generation_request(load_request("full"))
    for data in [request.dataset, load_request("full")["dataset"], {}]:
        with pytest.raises(TypeError, match="eligible PublicGuideData"):
            filter_eligible_data(data, request.filters)
    public = eligible_guide_data(request.dataset)
    with pytest.raises(TypeError, match="validated GuideFilters"):
        filter_eligible_data(public, {})
    empty = public.model_copy(update={"resources": ()})
    assert filter_eligible_data(empty, GuideFilters()).no_ordinary_matches is True
