"""Complete server-owned Social Services policy and safe failure diagnostics."""

import copy
import json

import pytest
from pydantic import ValidationError

from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.domain.eligibility import eligible_guide_data
from app.domain.mandatory import MissingSocialServices, validate_mandatory_services
from app.domain.validation import InvalidGuideRequest, validate_generation_request
from app.models.candidates import CandidateDataset
from app.models.mandatory import MandatoryPair, MandatoryPolicy
from scripts.demo_fixtures import FIXTURE_DIR, load_catalog, load_request


def dataset_for(scenario="full"):
    return validate_generation_request(load_request(scenario)).dataset


def check(dataset):
    return validate_mandatory_services(dataset, DEMO_MANDATORY_POLICY)


def test_demo_policy_matches_independent_fixture_declaration():
    fixture = json.loads((FIXTURE_DIR / "mandatory-policy.json").read_text())
    assert DEMO_MANDATORY_POLICY.model_dump(mode="json") == {
        key: fixture[key]
        for key in ["policyId", "requiredPairs", "requiredResourceFields", "requiredServiceFields"]
    }
    with pytest.raises(ValidationError):
        DEMO_MANDATORY_POLICY.required_pairs[0].service_id = "changed"
    with pytest.raises(ValidationError):
        DEMO_MANDATORY_POLICY.policy_id = "changed"


@pytest.mark.parametrize(
    "field,value",
    [
        ("requiredPairs", ()),
        ("requiredPairs", DEMO_MANDATORY_POLICY.required_pairs * 2),
        ("requiredResourceFields", ()),
        ("requiredResourceFields", ("name", "name")),
        ("requiredResourceFields", ("internalContact",)),
        ("requiredServiceFields", ()),
        ("requiredServiceFields", ("schedule", "schedule")),
        ("requiredServiceFields", ("internalNotes",)),
        ("policyId", " "),
    ],
)
def test_invalid_server_configuration_is_rejected(field, value):
    config = DEMO_MANDATORY_POLICY.model_dump()
    config[field] = value
    with pytest.raises(ValidationError):
        MandatoryPolicy.model_validate(config)


@pytest.mark.parametrize("scenario", ["full", "mixed-eligibility", "personalized", "no-matches"])
def test_valid_fixtures_pass_without_mutation_or_filtering(scenario):
    dataset = dataset_for(scenario)
    original = dataset.model_dump_json()
    assert check(dataset) is None
    assert dataset.model_dump_json() == original


@pytest.mark.parametrize(
    "scenario", ["missing-mandatory", "incomplete-mandatory", "invalid-mandatory"]
)
def test_fixture_policy_failures_match_independent_expected_pairs(scenario):
    expected = next(
        case["expected"] for case in load_catalog()["scenarios"] if case["id"] == scenario
    )
    with pytest.raises(MissingSocialServices) as caught:
        check(dataset_for(scenario))
    error = caught.value
    assert error.response.error.code == expected["errorCode"]
    assert [pair.model_dump() for pair in error.missing_pairs] == expected["missingMandatoryPairs"]
    assert [pair.model_dump() for pair in error.invalid_pairs] == expected["invalidMandatoryPairs"]
    assert len(error.response.error.issues) == (3 if scenario != "incomplete-mandatory" else 2)


@pytest.mark.parametrize(
    "scope,field,value,code",
    [
        ("resource", "active", False, "INACTIVE_MANDATORY_RESOURCE"),
        ("resource", "publicationStatus", "draft", "UNPUBLISHED_MANDATORY_RESOURCE"),
        ("resource", "publicationStatus", "pending_review", "UNPUBLISHED_MANDATORY_RESOURCE"),
        ("service", "active", False, "INACTIVE_MANDATORY_SERVICE"),
        ("service", "publicationStatus", "draft", "UNPUBLISHED_MANDATORY_SERVICE"),
        ("service", "publicationStatus", "pending_review", "UNPUBLISHED_MANDATORY_SERVICE"),
        ("service", "directAccess", False, "MANDATORY_DIRECT_ACCESS_REQUIRED"),
        ("service", "directAccess", None, "MANDATORY_DIRECT_ACCESS_REQUIRED"),
        ("service", "accessConditions", None, "MANDATORY_PUBLIC_FIELD_REQUIRED"),
    ],
)
def test_required_pair_never_bypasses_eligibility_or_content(scope, field, value, code):
    payload = load_request("full")
    resource = payload["dataset"]["resources"][0]
    target = resource if scope == "resource" else resource["services"][0]
    target[field] = value
    dataset = validate_generation_request(payload).dataset
    with pytest.raises(MissingSocialServices) as caught:
        check(dataset)
    error = caught.value
    assert error.missing_pairs == ()
    assert error.invalid_pairs == (DEMO_MANDATORY_POLICY.required_pairs[0],)
    (issue,) = error.response.error.issues
    path = "/dataset/resources/0" + ("/services/0" if scope == "service" else "")
    assert (issue.field, issue.code) == (f"{path}/{field}", code)
    assert "demo-sis, social-sis" in issue.message


def test_wrong_category_is_rejected_even_when_ids_and_eligibility_match():
    payload = load_request("full")
    payload["dataset"]["resources"][0]["services"][0].update(category="other", types=[])
    with pytest.raises(MissingSocialServices) as caught:
        check(validate_generation_request(payload).dataset)
    assert caught.value.response.error.issues[0].code == "MANDATORY_CATEGORY_MISMATCH"


def test_prefiltered_snapshot_needs_exact_pairs_under_the_configured_resource():
    dataset = dataset_for()
    dataset.resources = dataset.resources[:3]
    assert check(dataset) is None  # No ordinary resources are needed by this policy.
    misplaced = dataset.resources[0].services.pop()
    # Keep schema-valid resource/service lists and approved public names unchanged.
    replacement = copy.deepcopy(dataset.resources[1].services[0])
    replacement.id = "other-eligible-social-service"
    dataset.resources[0].services = [replacement]
    dataset.resources[1].services.append(misplaced)
    with pytest.raises(MissingSocialServices) as caught:
        check(dataset)
    assert caught.value.missing_pairs == (DEMO_MANDATORY_POLICY.required_pairs[0],)
    assert caught.value.response.error.issues[0].field == "/dataset/resources/0/services"
    assert caught.value.response.error.issues[0].code == "MISSING_MANDATORY_SERVICE"


def test_all_failures_are_reported_in_policy_order_without_echoing_source_values():
    dataset = dataset_for()
    dataset.resources[0].active = False
    dataset.resources[0].publication_status = "draft"
    dataset.resources[0].services[0].direct_access = None
    dataset.resources[1].services[0].access_conditions = None
    dataset.resources[1].services[0].observations = "FICTIONAL_PRIVATE_SENTINEL"
    dataset.resources[1].organization_id = "FICTIONAL_PRIVATE_SENTINEL"
    del dataset.resources[2]
    with pytest.raises(MissingSocialServices) as caught:
        check(dataset)
    error = caught.value
    assert error.invalid_pairs == DEMO_MANDATORY_POLICY.required_pairs[:2]
    assert error.missing_pairs == DEMO_MANDATORY_POLICY.required_pairs[2:]
    assert [issue.code for issue in error.response.error.issues] == [
        "INACTIVE_MANDATORY_RESOURCE",
        "UNPUBLISHED_MANDATORY_RESOURCE",
        "MANDATORY_DIRECT_ACCESS_REQUIRED",
        "MANDATORY_PUBLIC_FIELD_REQUIRED",
        "MISSING_MANDATORY_RESOURCE",
    ]
    assert "FICTIONAL_PRIVATE_SENTINEL" not in error.response.model_dump_json()
    assert "FICTIONAL_PRIVATE_SENTINEL" not in str(error)


def test_additional_social_services_are_allowed_and_remain_in_public_output():
    dataset = dataset_for()
    extra = copy.deepcopy(dataset.resources[0].services[0])
    extra.id = "extra-social-service"
    dataset.resources[0].services.append(extra)
    assert check(dataset) is None
    assert "extra-social-service" in [
        service.id for service in eligible_guide_data(dataset).resources[0].services
    ]


def test_server_policy_is_explicit_and_generation_request_cannot_override_it():
    dataset = dataset_for()
    with pytest.raises(TypeError):
        validate_mandatory_services(dataset)
    for policy in [None, {}, "demo-v1"]:
        with pytest.raises(TypeError, match="validated server MandatoryPolicy"):
            validate_mandatory_services(dataset, policy)
    payload = load_request("missing-mandatory")
    payload["mandatoryPolicy"] = {"requiredPairs": []}
    with pytest.raises(InvalidGuideRequest):
        validate_generation_request(payload)
    custom = MandatoryPolicy(
        policyId="test-explicit-policy",
        requiredPairs=(MandatoryPair(resourceId="different-id", serviceId="different-service"),),
        requiredResourceFields=("name",),
        requiredServiceFields=("schedule",),
    )
    with pytest.raises(MissingSocialServices) as caught:
        validate_mandatory_services(dataset, custom)
    assert caught.value.missing_pairs == custom.required_pairs
    assert "test-explicit-policy" in caught.value.response.error.message


def test_raw_candidates_and_public_projection_are_not_canonical_policy_input():
    for value in [
        {},
        load_request("full")["dataset"],
        CandidateDataset(language="ca", resources=[]),
        eligible_guide_data(dataset_for()),
    ]:
        with pytest.raises(TypeError, match="validated canonical GuideDataset"):
            check(value)


@pytest.mark.parametrize("field", ["name", "schedule", "address", "latitude"])
def test_missing_schema_required_public_details_fail_before_policy_validation(field):
    payload = load_request("full")
    resource = payload["dataset"]["resources"][0]
    target = (
        resource
        if field == "name"
        else resource["services"][0]
        if field == "schedule"
        else resource["location"]
    )
    del target[field]
    with pytest.raises(InvalidGuideRequest):
        validate_generation_request(payload)
