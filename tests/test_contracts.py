"""Validate meaningful contract boundaries, incomplete candidates, and safe diagnostics."""

import copy
import json
from pathlib import Path
from typing import get_args

import pytest
from pydantic import ValidationError

from app.domain.validation import InvalidGuideRequest, validate_generation_request
from app.models.candidates import CandidateResource, NormalizationResponse
from app.models.guides import GenerateGuideRequest
from app.models.taxonomy import TYPES_BY_CATEGORY, District, ServiceCategory, ServiceType

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def payload():
    return json.loads((ROOT / "examples/contracts/valid-request.json").read_text())


def set_path(payload, path, value):
    parent = payload
    for part in path[:-1]:
        parent = parent[part]
    parent[path[-1]] = value


SERVICE = ("dataset", "resources", 0, "services", 0)
LOCATION = ("dataset", "resources", 0, "location")


def test_wire_roundtrip_preserves_approved_text_unknowns_and_identifiers(payload):
    service = payload["dataset"]["resources"][0]["services"][0]
    service["schedule"] = "  Dilluns: 09:00–12:00\nExcepte festius.  "
    service["id"] = "0000000000000000001"
    parsed = validate_generation_request(payload)
    assert parsed.dataset.resources[0].services[0].direct_access is None
    assert parsed.dataset.resources[0].services[0].appointment.required is None
    assert parsed.model_dump(exclude_unset=True) == payload
    assert GenerateGuideRequest.model_validate_json(json.dumps(payload)) == parsed


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("dataset", "schemaVersion"), "2.0"),
        (("dataset", "language"), "en"),
        (("dataset", "sourceUpdatedAt"), "2026-02-30T10:00:00Z"),
        (("dataset", "sourceUpdatedAt"), "2026-11-28T10:00:00"),
        (("dataset", "sourceUpdatedAt"), 1795856400),
        (LOCATION + ("district",), "Ciutat Vella"),
        (LOCATION + ("latitude",), 90.01),
        (LOCATION + ("longitude",), -180.01),
        (LOCATION + ("latitude",), float("nan")),
        (LOCATION + ("longitude",), float("inf")),
        (LOCATION + ("latitude",), "41.38"),
        (LOCATION + ("longitude",), True),
        (LOCATION + ("googleMapsUrl",), "file:///private/source.xlsx"),
        (LOCATION + ("googleMapsUrl",), "https://user:secret@example.org"),
        (LOCATION + ("googleMapsUrl",), " https://example.org"),
        (LOCATION + ("googleMapsUrl",), "https:example.org"),
        (LOCATION + ("googleMapsUrl",), "https://example.org\\private"),
        (SERVICE + ("id",), 12345678901234567890),
        (SERVICE + ("schedule",), " \n\t"),
        (SERVICE + ("active",), "true"),
        (SERVICE + ("directAccess",), 1),
        (SERVICE + ("category",), "unknown"),
        (SERVICE + ("types",), ["unregistered_type"]),
        (SERVICE + ("types",), ["luggage"]),
        (SERVICE + ("types",), ["shower", "shower"]),
        (SERVICE + ("publicationStatus",), "approved"),
        (("options", "language"), "ca"),
        (("options", "pageSize"), "A3"),
        (("options", "colorMode"), "gray"),
        (("filters", "districts"), ["sant_marti", "sant_marti"]),
        (("filters", "serviceTypes"), ["shower", "shower"]),
        (("filters", "categories"), ["hygiene", "hygiene"]),
        (("filters", "serviceTypes"), ["unknown"]),
        (("filters", "categories"), ["unknown"]),
        (("filters",), None),
        (("options",), None),
        (("dataset", "resources", 0, "services"), []),
        (("dataset", "resources", 0, "privateContact"), "PRIVATE_SENTINEL"),
    ],
)
def test_invalid_fields_have_precise_paths_and_safe_diagnostics(payload, path, value):
    set_path(payload, path, value)
    with pytest.raises(InvalidGuideRequest) as caught:
        validate_generation_request(payload)
    response = caught.value.response.model_dump()
    assert response["error"]["code"] == "INVALID_REQUEST"
    expected = "/" + "/".join(str(part) for part in path)
    assert any(issue["field"].startswith(expected) for issue in response["error"]["issues"])
    assert "PRIVATE_SENTINEL" not in json.dumps(response)
    assert all("input" not in issue and "ctx" not in issue for issue in response["error"]["issues"])


@pytest.mark.parametrize(
    "path",
    [
        LOCATION + ("longitude",),
        SERVICE + ("schedule",),
        SERVICE + ("directAccess",),
        SERVICE + ("active",),
    ],
)
def test_missing_prerequisites_are_not_defaulted(payload, path):
    parent = payload
    for part in path[:-1]:
        parent = parent[part]
    del parent[path[-1]]
    with pytest.raises(InvalidGuideRequest) as caught:
        validate_generation_request(payload)
    assert any(
        issue.code == "REQUIRED_FIELD" and issue.field.endswith("/" + path[-1])
        for issue in caught.value.response.error.issues
    )


def test_id_uniqueness_scope_and_category_membership(payload):
    resource = payload["dataset"]["resources"][0]
    resource["services"].append(copy.deepcopy(resource["services"][0]))
    with pytest.raises(InvalidGuideRequest) as caught:
        validate_generation_request(payload)
    assert caught.value.response.error.issues[0].field == "/dataset/resources/0/services/1/id"
    resource["services"].pop()
    payload["dataset"]["resources"].append(copy.deepcopy(resource))
    with pytest.raises(InvalidGuideRequest) as caught:
        validate_generation_request(payload)
    assert caught.value.response.error.issues[0].field == "/dataset/resources/1/id"
    payload["dataset"]["resources"][1]["id"] = "another-location"
    assert len(validate_generation_request(payload).dataset.resources) == 2


def test_empty_filters_and_draft_unknown_access_are_schema_valid(payload):
    payload.pop("filters")
    payload.pop("options")
    service = payload["dataset"]["resources"][0]["services"][0]
    service.update(publicationStatus="draft", active=False, types=[])
    request = validate_generation_request(payload)
    assert request.filters.service_types == []
    assert request.options.language == "es"
    assert request.dataset.resources[0].services[0].direct_access is None
    assert request.dataset.resources[0].services[0].publication_status == "draft"


@pytest.mark.parametrize(
    "field,value",
    [
        ("email", "PRIVATE_SENTINEL"),
        ("email", "Display <name@example.org>"),
        ("website", "javascript:PRIVATE_SENTINEL"),
        ("phone", 934000000),
    ],
)
def test_invalid_public_contact_is_not_coerced_or_echoed(payload, field, value):
    payload["dataset"]["resources"][0]["publicContact"] = {field: value}
    with pytest.raises(InvalidGuideRequest) as caught:
        validate_generation_request(payload)
    assert "PRIVATE_SENTINEL" not in caught.value.response.model_dump_json()


def test_valid_public_contact_and_urls_are_preserved(payload):
    contact = {
        "email": "Contact@example.org",
        "phone": "+34 000 000 000",
        "website": "https://example.org/approved?lang=ca",
    }
    payload["dataset"]["resources"][0]["publicContact"] = contact
    assert (
        validate_generation_request(payload).dataset.resources[0].public_contact.model_dump()
        == contact
    )


def test_incomplete_normalization_is_separate_and_never_auto_approved():
    data = json.loads((ROOT / "examples/contracts/normalization-candidates.json").read_text())
    response = NormalizationResponse.model_validate(data)
    candidate = response.dataset.resources[0]
    assert candidate.active is None and candidate.publication_status is None
    assert candidate.services[0].direct_access is None
    with pytest.raises(InvalidGuideRequest):
        validate_generation_request({"dataset": response.dataset.model_dump()})
    with pytest.raises(ValidationError):
        CandidateResource.model_validate({"sourceRow": 12, "publicationStatus": "published"})


def test_candidate_defaults_are_not_shared():
    first = CandidateResource(sourceRow=12)
    second = CandidateResource(sourceRow=13)
    first.location.address = "FICTIONAL"
    assert second.location.address is None


def test_taxonomy_registry_and_literals_agree():
    values = [value for group in TYPES_BY_CATEGORY.values() for value in group]
    assert len(values) == len(set(values))
    assert set(values) == set(get_args(ServiceType))
    assert set(TYPES_BY_CATEGORY) == set(get_args(ServiceCategory))
    assert len(get_args(District)) == 10


def test_invalid_example_reports_multiple_fields_and_json_pointer_escaping():
    data = json.loads((ROOT / "examples/contracts/invalid-request.json").read_text())
    data["private~/key"] = "PRIVATE_SENTINEL"
    with pytest.raises(InvalidGuideRequest) as caught:
        validate_generation_request(data)
    issues = caught.value.response.error.issues
    assert len(issues) >= 6
    assert any(issue.field == "/private~0~1key" for issue in issues)
