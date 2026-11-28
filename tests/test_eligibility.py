"""Publication/access matrix, public-field isolation, and mixed snapshot regression."""

import copy
import itertools

import pytest
from pydantic import ValidationError

from app.domain.eligibility import eligible_guide_data
from app.domain.validation import InvalidGuideRequest, validate_generation_request
from app.models.candidates import CandidateDataset
from app.models.dataset import (
    Appointment,
    GuideDataset,
    Location,
    Pets,
    PublicContact,
    Resource,
    Service,
    Women,
)
from scripts.demo_fixtures import load_request


def single_resource():
    payload = load_request("full")
    payload["dataset"]["resources"] = [payload["dataset"]["resources"][0]]
    return payload


# Each parent/child publication and active-state combination, including all three
# access values. Only one combination may appear, even for Social Services.
@pytest.mark.parametrize(
    "resource_active,resource_status,service_active,service_status,direct_access",
    list(
        itertools.product(
            [True, False],
            ["draft", "pending_review", "published"],
            [True, False],
            ["draft", "pending_review", "published"],
            [True, False, None],
        )
    ),
)
def test_every_parent_and_service_eligibility_combination(
    resource_active,
    resource_status,
    service_active,
    service_status,
    direct_access,
):
    payload = single_resource()
    resource = payload["dataset"]["resources"][0]
    resource.update(active=resource_active, publicationStatus=resource_status)
    resource["services"][0].update(
        active=service_active, publicationStatus=service_status, directAccess=direct_access
    )
    result = eligible_guide_data(validate_generation_request(payload).dataset)
    expected = (
        resource_active
        and resource_status == "published"
        and service_active
        and service_status == "published"
        and direct_access is True
    )
    assert bool(result.resources) is expected
    if expected:
        assert [service.id for service in result.resources[0].services] == ["social-sis"]


def test_mixed_snapshot_retains_all_eligible_services_without_applying_filters():
    payload = load_request("mixed-eligibility")
    original = copy.deepcopy(payload)
    result = eligible_guide_data(validate_generation_request(payload).dataset)
    assert {
        resource.id: [service.id for service in resource.services] for resource in result.resources
    } == {
        "demo-sis": ["social-sis", "unrelated-shower"],
        "demo-saier": ["social-saier"],
        "demo-cuesb": ["social-cuesb"],
        "demo-a": ["shower", "lunch", "luggage", "unrelated-laundry"],
        "demo-b": ["shower", "lunch"],
        "demo-c": ["luggage", "shower"],
    }
    assert payload == original


def test_resource_with_no_eligible_services_is_removed_and_no_mandatory_rule_is_run():
    payload = single_resource()
    payload["dataset"]["resources"][0]["services"][0]["directAccess"] = None
    dataset = validate_generation_request(payload).dataset
    assert eligible_guide_data(dataset).resources == ()
    dataset.resources.clear()
    assert eligible_guide_data(dataset).resources == ()


def test_full_fixture_preserves_all_eligible_locations_and_services():
    dataset = validate_generation_request(load_request("full")).dataset
    result = eligible_guide_data(dataset)
    assert len(result.resources) == 40
    assert sum(len(resource.services) for resource in result.resources) == 78
    assert [resource.id for resource in result.resources] == [
        resource.id for resource in dataset.resources
    ]


def test_public_details_and_unknown_detail_flags_are_preserved_without_changing_facts():
    payload = single_resource()
    resource = payload["dataset"]["resources"][0]
    resource["publicContact"] = {
        "phone": "+34 000 000 000",
        "email": "Fixture@example.org",
        "website": "https://example.org/fictional",
    }
    resource["location"].update(
        directions="  Indicació fictícia.\nEntrada de prova.  ",
        googleMapsUrl="https://example.org/fictional-map",
    )
    service = resource["services"][0]
    service.update(
        schedule="  Dilluns: 09:00–12:00\nExcepte festius.  ",
        accessConditions="  Text fictici aprovat per a la simulació.  ",
        observations="Excepcions fictícies; conservar íntegrament.",
        appointment={"required": True, "instructions": "FICTICIO: pedir cita."},
        women={
            "dedicatedService": None,
            "details": "FICTICIO: sin confirmar.",
            "schedule": "FICTICIO: 10:00–11:00",
        },
        pets={
            "allowed": False,
            "details": "FICTICIO: espera en la entrada.",
            "schedule": "FICTICIO: 09:00–10:00",
        },
    )
    canonical = validate_generation_request(payload).dataset
    snapshot = canonical.model_dump_json()
    result = eligible_guide_data(canonical)
    public = result.model_dump(mode="json", exclude_none=True)
    projected = public["resources"][0]
    assert projected["location"] == resource["location"]
    assert projected["publicContact"] == resource["publicContact"]
    for key in ["schedule", "accessConditions", "observations", "appointment", "pets"]:
        assert projected["services"][0][key] == service[key]
    assert result.resources[0].services[0].women.dedicated_service is None
    assert result.source_updated_at == canonical.source_updated_at
    assert result.language == canonical.language
    assert canonical.model_dump_json() == snapshot
    canonical.resources[0].location.address = "CHANGED SOURCE AFTER PROJECTION"
    canonical.resources[0].services[0].appointment.instructions = "CHANGED SOURCE AFTER PROJECTION"
    canonical.resources[0].services[0].types.clear()
    assert result.resources[0].location.address != "CHANGED SOURCE AFTER PROJECTION"
    assert result.resources[0].services[0].appointment.instructions == "FICTICIO: pedir cita."
    assert result.resources[0].services[0].types == ("sis",)
    with pytest.raises(ValidationError):
        result.resources[0].location.address = "MUTATION"
    with pytest.raises(ValidationError):
        result.resources[0].services[0].pets.allowed = True


@pytest.mark.parametrize("value", [1, "true", "yes"])
def test_in_process_truthy_flags_cannot_bypass_explicit_true(value):
    # model_copy skips schema validation; adapters must not exploit truthiness.
    dataset = validate_generation_request(single_resource()).dataset
    resource = dataset.resources[0]
    service = resource.services[0]
    for field in ["active", "direct_access"]:
        changed = service.model_copy(update={field: value})
        parent = resource.model_copy(update={"services": [changed]})
        assert (
            eligible_guide_data(dataset.model_copy(update={"resources": [parent]})).resources == ()
        )
    parent = resource.model_copy(update={"active": value})
    assert eligible_guide_data(dataset.model_copy(update={"resources": [parent]})).resources == ()


def test_future_private_fields_cannot_leak_from_any_source_model_level():
    class InternalLocation(Location):
        edit_link: str = "FICTIONAL_PRIVATE_SENTINEL"

    class InternalContact(PublicContact):
        caller_name: str = "FICTIONAL_PRIVATE_SENTINEL"

    class InternalAppointment(Appointment):
        internal_note: str = "FICTIONAL_PRIVATE_SENTINEL"

    class InternalWomen(Women):
        internal_note: str = "FICTIONAL_PRIVATE_SENTINEL"

    class InternalPets(Pets):
        internal_note: str = "FICTIONAL_PRIVATE_SENTINEL"

    class InternalService(Service):
        submission_id: str = "FICTIONAL_PRIVATE_SENTINEL"

    class InternalResource(Resource):
        caller_name: str = "FICTIONAL_PRIVATE_SENTINEL"

    class InternalDataset(GuideDataset):
        internal_note: str = "FICTIONAL_PRIVATE_SENTINEL"

    source = single_resource()["dataset"]
    resource = source["resources"][0]
    resource["location"] = InternalLocation.model_validate(resource["location"])
    resource["publicContact"] = InternalContact(email="public@example.org")
    resource["organizationId"] = "FICTIONAL_PRIVATE_ORGANIZATION_IDENTIFIER"
    service = InternalService.model_validate(resource["services"][0])
    service.appointment = InternalAppointment(
        required=None, instructions="Fictional public details"
    )
    service.women = InternalWomen(dedicatedService=None)
    service.pets = InternalPets(allowed=None)
    resource["services"] = [service]
    source["resources"] = [InternalResource.model_validate(resource)]
    canonical = InternalDataset.model_validate(source)
    assert "FICTIONAL_PRIVATE_SENTINEL" in canonical.model_dump_json(serialize_as_any=True)
    public = eligible_guide_data(canonical).model_dump_json(serialize_as_any=True)
    for secret in [
        "FICTIONAL_PRIVATE_SENTINEL",
        "FICTIONAL_PRIVATE_ORGANIZATION_IDENTIFIER",
        "publicationStatus",
        "active",
        "directAccess",
        "organizationId",
        "submissionId",
        "callerName",
        "editLink",
        "internalNote",
    ]:
        assert secret not in public
    assert "public@example.org" in public and "Fictional public details" in public


def test_raw_private_fields_are_rejected_before_eligibility_and_candidates_are_not_promoted():
    with pytest.raises(InvalidGuideRequest) as caught:
        validate_generation_request(load_request("private-field"))
    assert "FICTIONAL_PRIVATE_SENTINEL" not in caught.value.response.model_dump_json()
    candidate = CandidateDataset(language="ca", resources=[])
    for invalid in [candidate, load_request("full")["dataset"], {}]:
        with pytest.raises(TypeError, match="validated canonical GuideDataset"):
            eligible_guide_data(invalid)
