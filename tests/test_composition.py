"""Public document integrity, reproducible ordering, and Madrid generation dates."""

import copy
from datetime import UTC, datetime, timedelta
from typing import get_args

import pytest
from pydantic import ValidationError

from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.domain.composition import NO_MATCHES_NOTICE, compose_guide
from app.domain.filtering import GuideSelection, select_guide_data
from app.domain.labels import CATEGORY_LABELS, DISTRICT_LABELS, TYPE_LABELS
from app.domain.validation import validate_generation_request
from app.models.guides import GuideFilters, GuideOptions
from app.models.taxonomy import District, ServiceCategory, ServiceType
from scripts.demo_fixtures import load_catalog, load_request

INSTANT = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)


def selection_for(request):
    return select_guide_data(request.dataset, request.filters, DEMO_MANDATORY_POLICY)


def compose(request):
    return compose_guide(
        selection_for(request), request.filters, request.options, clock=lambda: INSTANT
    )


def entries(document):
    return [entry for section in document.sections for entry in section.entries]


@pytest.mark.parametrize(
    "scenario",
    [case for case in load_catalog()["scenarios"] if case["expected"]["outcome"] == "selection"],
    ids=lambda case: case["id"],
)
def test_every_selected_service_appears_once_with_matching_map_reference(scenario):
    request = validate_generation_request(load_request(scenario["id"]))
    selection = selection_for(request)
    document = compose(request)
    expected = {
        (resource.id, service.id): service
        for resource in selection.data.resources
        for service in resource.services
    }
    actual = {}
    locations = {location.resource_id: location for location in document.locations}
    for section in document.sections:
        assert section.entries
        for entry in section.entries:
            assert entry.services
            assert locations[entry.resource_id].map_number == entry.map_number
            assert locations[entry.resource_id].location == entry.location
            for service in entry.services:
                assert service.category == section.category
                key = (entry.resource_id, service.id)
                assert key not in actual
                actual[key] = service
    assert actual == expected
    assert set(locations) == set(scenario["expected"]["serviceIdsByResource"])
    assert [location.map_number for location in document.locations] == list(
        range(1, len(locations) + 1)
    )
    assert bool(document.no_matches_notice) is scenario["expected"]["noMatchingServicesNotice"]
    assert document.sections[0].category == "social_services"


def test_shared_numbers_across_categories_and_services_at_one_location():
    document = compose(validate_generation_request(load_request("full")))
    at_a = [entry for entry in entries(document) if entry.resource_id == "demo-a"]
    assert len(at_a) == 3  # Hygiene, food, storage.
    assert len({entry.map_number for entry in at_a}) == 1
    assert sum(location.resource_id == "demo-a" for location in document.locations) == 1
    request = validate_generation_request(load_request("category-or-type"))
    document = compose(request)
    hygiene = next(section for section in document.sections if section.category == "hygiene")
    at_a = next(entry for entry in hygiene.entries if entry.resource_id == "demo-a")
    assert [service.id for service in at_a.services] == ["shower", "unrelated-laundry"]


def test_location_identity_is_resource_id_not_organization_name_or_coordinates():
    request = validate_generation_request(load_request("full"))
    first, second = [
        next(r for r in request.dataset.resources if r.id == identifier)
        for identifier in ["demo-01", "demo-02"]
    ]
    assert first.organization_id == second.organization_id
    second.name = first.name
    # Keep distinct canonical locations distinct, even for coincident coordinates.
    second.location = copy.deepcopy(first.location)
    document = compose(request)
    by_id = {location.resource_id: location for location in document.locations}
    assert by_id[first.id].map_number != by_id[second.id].map_number
    assert len(document.locations) == 40


def test_order_and_serialization_are_independent_of_source_and_filter_array_order():
    request = validate_generation_request(load_request("category-or-type"))
    expected = compose(request).model_dump_json()
    request.dataset.resources.reverse()
    for resource in request.dataset.resources:
        resource.services.reverse()
    request.filters.categories.reverse()
    request.filters.service_types.reverse()
    request.filters.districts.reverse()
    assert compose(request).model_dump_json() == expected


def test_document_order_is_explicit_and_ids_are_opaque_case_sensitive_strings():
    request = validate_generation_request(load_request("full"))
    resource = next(r for r in request.dataset.resources if r.id == "demo-a")
    resource.id = "Z-resource"
    second = next(r for r in request.dataset.resources if r.id == "demo-b")
    second.id = "a-resource"
    document = compose(request)
    identifiers = [location.resource_id for location in document.locations]
    assert identifiers == sorted(identifiers)
    assert identifiers.index("Z-resource") < identifiers.index("a-resource")
    assert [section.category for section in document.sections] == list(get_args(ServiceCategory))
    for section in document.sections:
        assert [entry.map_number for entry in section.entries] == sorted(
            entry.map_number for entry in section.entries
        )
        for entry in section.entries:
            assert [service.id for service in entry.services] == sorted(
                service.id for service in entry.services
            )


@pytest.mark.parametrize(
    "instant,date_label,offset_hours",
    [
        (datetime(2026, 11, 28, 23, 30, tzinfo=UTC), "29/11/2026", 1),
        (datetime(2026, 6, 30, 22, 30, tzinfo=UTC), "01/07/2026", 2),
        (datetime(2026, 3, 29, 0, 30, tzinfo=UTC), "29/03/2026", 1),
        (datetime(2026, 3, 29, 1, 30, tzinfo=UTC), "29/03/2026", 2),
        (datetime(2026, 10, 25, 0, 30, tzinfo=UTC), "25/10/2026", 2),
        (datetime(2026, 10, 25, 1, 30, tzinfo=UTC), "25/10/2026", 1),
    ],
)
def test_injected_clock_uses_madrid_date_and_daylight_saving_time(
    instant, date_label, offset_hours
):
    request = validate_generation_request(load_request("full"))
    calls = []

    def clock():
        calls.append(1)
        return instant

    document = compose_guide(selection_for(request), request.filters, request.options, clock=clock)
    assert calls == [1]
    # Compare instants in UTC, including the ambiguous autumn clock-change hour.
    assert document.generated_at.astimezone(UTC) == instant
    assert document.generated_at.utcoffset() == timedelta(hours=offset_hours)
    assert document.generation_date_label == date_label
    assert document.generation_date == document.generated_at.date()
    assert document.source_updated_at == request.dataset.source_updated_at


@pytest.mark.parametrize("bad_time", [datetime(2026, 11, 28), None, "2026-11-28"])
def test_clock_must_return_an_aware_datetime(bad_time):
    request = validate_generation_request(load_request("full"))
    with pytest.raises(ValueError, match="timezone-aware datetime"):
        compose_guide(
            selection_for(request), request.filters, request.options, clock=lambda: bad_time
        )


@pytest.mark.parametrize("scenario", ["full", "empty-filters"])
def test_full_summary_refers_only_to_supplied_snapshot(scenario):
    document = compose(validate_generation_request(load_request(scenario)))
    assert document.summary.mode == "full"
    assert "conjunto de datos publicado facilitado" in document.summary.text
    assert (
        document.summary.categories
        == document.summary.service_types
        == document.summary.districts
        == ()
    )


def test_personalized_summary_has_readable_labels_and_retains_filter_identity():
    document = compose(validate_generation_request(load_request("personalized")))
    assert document.summary.mode == "personalized"
    assert [(item.id, item.label) for item in document.summary.service_types] == [
        ("shower", "Duchas"),
        ("luggage", "Consigna"),
    ]
    assert [(item.id, item.label) for item in document.summary.districts] == [
        ("ciutat_vella", "Ciutat Vella"),
        ("sant_marti", "Sant Martí"),
    ]
    assert "Servicios Sociales" in document.summary.text
    assert " o " in document.summary.text
    assert document.no_matches_notice is None


@pytest.mark.parametrize("filters", [{"categories": ["hygiene"]}, {"districts": ["gracia"]}])
def test_summary_identifies_unrestricted_dimensions(filters):
    request = validate_generation_request(load_request("full"))
    request.filters = GuideFilters.model_validate(filters)
    assert "sin restricción" in compose(request).summary.text


def test_zero_matches_notice_keeps_social_services_and_omits_empty_sections():
    document = compose(validate_generation_request(load_request("no-matches")))
    assert document.no_matches_notice == NO_MATCHES_NOTICE
    assert "conjunto de datos publicado facilitado" in document.no_matches_notice
    assert [section.category for section in document.sections] == ["social_services"]
    assert len(document.locations) == 3


def test_source_wording_optional_details_and_metadata_survive_without_mutation():
    request = validate_generation_request(load_request("full"))
    request.options = GuideOptions(colorMode="monochrome")
    snapshot = request.model_dump_json()
    selection = selection_for(request)
    selected_snapshot = selection.data.model_dump_json()
    document = compose_guide(selection, request.filters, request.options, clock=lambda: INSTANT)
    source = {resource.id: resource for resource in selection.data.resources}
    for entry in entries(document):
        resource = source[entry.resource_id]
        assert entry.name == resource.name
        assert entry.location == resource.location
        assert entry.public_contact == resource.public_contact
        for service in entry.services:
            assert (
                service.model_dump_json()
                == next(
                    item for item in resource.services if item.id == service.id
                ).model_dump_json()
            )
    long_service = next(
        service
        for entry in entries(document)
        for service in entry.services
        if service.id == "legal-long"
    )
    assert len(long_service.observations) > 5000
    assert long_service.observations.endswith(
        "FIN DEL TEXTO FICTICIO — CONSERVAR ESTA ÚLTIMA LÍNEA."
    )
    assert document.content_language == request.dataset.language
    assert document.language == "es" and document.page_size == "A4"
    assert document.color_mode == "monochrome"
    assert request.model_dump_json() == snapshot
    assert selection.data.model_dump_json() == selected_snapshot
    with pytest.raises(ValidationError):
        document.sections[0].entries[0].services[0].schedule = "changed"
    with pytest.raises(ValidationError):
        document.locations[0].map_number = 99


def test_composition_does_not_reintroduce_private_source_metadata():
    request = validate_generation_request(load_request("full"))
    request.dataset.resources[0].organization_id = "FICTIONAL_PRIVATE_SENTINEL"
    serialized = compose(request).model_dump_json(serialize_as_any=True)
    for forbidden in [
        "FICTIONAL_PRIVATE_SENTINEL",
        "organizationId",
        "publicationStatus",
        "directAccess",
    ]:
        assert forbidden not in serialized


def test_template_labels_cover_entire_supported_registry():
    assert set(CATEGORY_LABELS) == set(get_args(ServiceCategory))
    assert set(TYPE_LABELS) == set(get_args(ServiceType))
    assert set(DISTRICT_LABELS) == set(get_args(District))


def test_composition_requires_domain_selection_and_validated_request_options():
    request = validate_generation_request(load_request("full"))
    for invalid in [request.dataset, {}, selection_for(request).data]:
        with pytest.raises(TypeError, match="validated GuideSelection"):
            compose_guide(invalid, request.filters, request.options)
    for filters, options in [({}, request.options), (request.filters, {})]:
        with pytest.raises(TypeError, match="validated GuideFilters and GuideOptions"):
            compose_guide(selection_for(request), filters, options)


def test_low_level_empty_selection_has_no_empty_sections_or_map_locations():
    request = validate_generation_request(load_request("full"))
    empty = selection_for(request).data.model_copy(update={"resources": ()})
    document = compose_guide(
        GuideSelection(empty), request.filters, request.options, clock=lambda: INSTANT
    )
    assert document.sections == document.locations == ()
    assert document.no_matches_notice is not None
