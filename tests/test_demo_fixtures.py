"""Keep fixture inputs and independent expectations usable by later domain/render tests."""

import json

import pytest

from app.domain.validation import InvalidGuideRequest, validate_generation_request
from scripts.demo_fixtures import FIXTURE_DIR, check_schema_cases, load_catalog, load_request


def test_catalog_structural_outcomes():
    assert check_schema_cases() == len(load_catalog()["scenarios"])


def test_full_fixture_capacity_geography_categories_and_print_stress():
    request = validate_generation_request(load_request("full"))
    resources = request.dataset.resources
    services = [service for resource in resources for service in resource.services]
    assert len(resources) >= 40
    assert len(services) >= 76
    assert len({resource.location.district for resource in resources}) == 10
    assert len({service.category for service in services}) == 11
    assert any(len(service.types) > 1 for service in services)
    assert any(len(service.observations or "") > 5000 for service in services)
    assert all(resource.name.startswith("FICTICIO") for resource in resources)
    assert all(resource.location.address.startswith("DIRECCIÓN FICTICIA") for resource in resources)

    # Distinct addresses/IDs at nearby points exercise marker overlap handling later.
    by_id = {resource.id: resource for resource in resources}
    first, nearby = by_id["demo-a"], by_id["demo-01"]
    assert first.location.address != nearby.location.address
    assert 0 < abs(first.location.latitude - nearby.location.latitude) < 0.0001
    assert by_id["demo-01"].organization_id == by_id["demo-02"].organization_id
    assert by_id["demo-01"].location != by_id["demo-02"].location


def test_expectation_references_and_mandatory_pairs_are_complete():
    catalog = load_catalog()
    policy = json.loads((FIXTURE_DIR / catalog["policyFile"]).read_text())
    required = {(item["resourceId"], item["serviceId"]) for item in policy["requiredPairs"]}
    assert required == {
        ("demo-sis", "social-sis"),
        ("demo-saier", "social-saier"),
        ("demo-cuesb", "social-cuesb"),
    }
    ids = [case["id"] for case in catalog["scenarios"]]
    assert len(ids) == len(set(ids))
    for case in catalog["scenarios"]:
        assert set(case["request"]) <= {"filters", "options"}
        assert case["datasetFile"] == case["datasetFile"].split("/")[-1]
        if case["expected"]["outcome"] != "selection":
            continue
        payload = load_request(case["id"])
        source_pairs = {
            (resource["id"], service["id"])
            for resource in payload["dataset"]["resources"]
            for service in resource["services"]
        }
        selected = case["expected"]["serviceIdsByResource"]
        expected_pairs = {
            (resource_id, service_id)
            for resource_id, service_ids in selected.items()
            for service_id in service_ids
        }
        assert required <= expected_pairs <= source_pairs, case["id"]
        assert all(values and len(values) == len(set(values)) for values in selected.values())
        if case["id"] in ("full", "empty-filters"):
            assert expected_pairs == source_pairs


def test_mixed_fixture_covers_unpublished_inactive_and_uncertain_access():
    resources = validate_generation_request(load_request("mixed-eligibility")).dataset.resources
    services = [service for resource in resources for service in resource.services]
    assert {resource.publication_status for resource in resources} == {
        "draft",
        "pending_review",
        "published",
    }
    assert {service.publication_status for service in services} == {
        "draft",
        "pending_review",
        "published",
    }
    assert {service.direct_access for service in services} == {True, False, None}
    assert any(not resource.active for resource in resources)
    assert any(not service.active for service in services)


def test_private_failure_fixture_uses_only_an_invented_sentinel_and_safe_errors():
    payload = load_request("private-field")
    sentinel = payload["dataset"]["resources"][3]["internalContact"]
    assert sentinel.startswith("FICTIONAL_PRIVATE_SENTINEL")
    with pytest.raises(InvalidGuideRequest) as caught:
        validate_generation_request(payload)
    assert sentinel not in caught.value.response.model_dump_json()


def test_loading_requests_does_not_share_mutable_source_data():
    first = load_request("full")
    first["dataset"]["resources"].clear()
    assert len(load_request("full")["dataset"]["resources"]) >= 40
