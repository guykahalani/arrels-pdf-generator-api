"""HTTP framing, shared prerequisites, safe errors and accurate OpenAPI metadata."""

import asyncio
import json
import subprocess
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError
from starlette.requests import Request

from app.api import guides
from app.api.errors import HttpRequestError
from app.api.json_body import read_guide_json
from app.core.config import Settings
from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.geography.bundle import load_geography
from app.geography.coordinates import Bounds, GeographyError
from app.main import create_app
from app.models.mandatory import MandatoryPolicy
from app.rendering import maps, template
from app.rendering.template import DEMO_BRANDING
from app.services.errors import ERRORS, GuideGenerationError, generation_error
from app.services.generation import PdfGenerator
from app.services.prerequisites import GuideInputLimits, prepare_guide_request
from scripts.demo_fixtures import load_catalog, load_request

URL = "/v1/guides/validate"


def configured(**overrides):
    return create_app(
        Settings(_env_file=None, environment="test", mandatory_policy="demo-v1", **overrides)
    )


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    with TestClient(configured()) as client:
        yield client
    assert not list(tmp_path.iterdir())


@pytest.fixture(autouse=True)
def isolate_environment(monkeypatch):
    for name in [
        "ARRELS_ENVIRONMENT",
        "ARRELS_DOCS_ENABLED",
        "ARRELS_MANDATORY_POLICY",
        "ARRELS_MAX_REQUEST_BYTES",
        "ARRELS_MAX_RESOURCES",
        "ARRELS_MAX_SERVICES",
    ]:
        monkeypatch.delenv(name, raising=False)


def envelope(response, status, code):
    assert response.status_code == status
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message", "issues"}
    assert body["error"]["code"] == code
    assert "PRIVATE_SENTINEL" not in response.text
    return body["error"]


@pytest.mark.parametrize("scenario", load_catalog()["scenarios"], ids=lambda item: item["id"])
def test_all_authored_requests_have_expected_http_outcomes_without_rendering(
    client, monkeypatch, scenario
):
    def unexpected(*args, **kwargs):
        pytest.fail("Validation must not draw documents, load fonts, or start subprocesses")

    monkeypatch.setattr(maps, "_svg", unexpected)
    monkeypatch.setattr(template, "_template_assets", unexpected)
    monkeypatch.setattr(subprocess, "Popen", unexpected)
    expected = scenario["expected"]
    response = client.post(URL, json=load_request(scenario["id"]))
    if expected["outcome"] == "selection":
        counts = expected["serviceIdsByResource"]
        assert response.status_code == 200
        assert response.json() == {
            "valid": True,
            "policyId": "demo-v1",
            "selectedResourceCount": len(counts),
            "selectedServiceCount": sum(len(value) for value in counts.values()),
            "noOrdinaryMatches": expected["noMatchingServicesNotice"],
        }
        assert response.headers["cache-control"] == "no-store"
    else:
        error = envelope(response, 422, expected["errorCode"])
        assert error["issues"]
        assert all(item["field"].startswith("/") for item in error["issues"])
        if not expected["schemaValid"]:
            assert {(item["field"], item["code"]) for item in error["issues"]} == {
                (item["field"], item["code"]) for item in expected["issues"]
            }


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"{",
        b'{"PRIVATE_SENTINEL":',
        b"{} trailing",
        b"\xff",
        b"NaN",
        b"Infinity",
        b'{"dataset":{},"dataset":{"PRIVATE_SENTINEL":1}}',
        b'"\\ud800"',
    ],
)
def test_malformed_json_is_safe_400(client, body):
    envelope(
        client.post(URL, content=body, headers={"Content-Type": "application/json"}),
        400,
        "MALFORMED_JSON",
    )


@pytest.mark.parametrize(
    "body", [b"null", b"[]", b"true", b'"PRIVATE_SENTINEL"', b"[" * 1500 + b"]" * 1500]
)
def test_valid_json_with_wrong_root_type_is_422(client, body):
    error = envelope(
        client.post(URL, content=body, headers={"Content-Type": "application/json"}),
        422,
        "INVALID_REQUEST",
    )
    assert error["issues"][0]["field"] == ""


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Content-Type": "text/plain"},
        {"Content-Type": "application/xml"},
        {"Content-Type": "application/json; charset=latin-1"},
        {"Content-Type": "application/json", "Content-Encoding": "gzip"},
    ],
)
def test_unsupported_media_is_415_before_json_parsing(client, headers):
    envelope(
        client.post(URL, content=b"PRIVATE_SENTINEL", headers=headers),
        415,
        "UNSUPPORTED_MEDIA_TYPE",
    )


def test_utf8_json_parameters_preserve_non_ascii_text(client):
    body = json.dumps(load_request("personalized"), ensure_ascii=False).encode("utf-8")
    response = client.post(
        URL, content=body, headers={"Content-Type": 'Application/JSON; Charset="UTF-8"'}
    )
    assert response.status_code == 200


def test_body_limit_counts_utf8_bytes_and_accepts_exact_boundary():
    body = json.dumps(load_request("personalized"), ensure_ascii=False).encode("utf-8")
    for maximum, status in [(len(body), 200), (len(body) - 1, 413)]:
        with TestClient(configured(max_request_bytes=maximum)) as client:
            response = client.post(URL, content=body, headers={"Content-Type": "application/json"})
        assert response.status_code == status
        if status == 413:
            envelope(response, 413, "REQUEST_TOO_LARGE")


@pytest.mark.parametrize("setting", ["max_resources", "max_services"])
def test_configured_count_limits_are_413_for_validation_and_generation(setting):
    raw = load_request("personalized")
    with TestClient(configured(**{setting: 1})) as client:
        error = envelope(client.post(URL, json=raw), 413, "GUIDE_INPUT_TOO_LARGE")
        assert error["issues"][0]["field"] == "/dataset/resources"
        assert error["issues"][0]["code"] == (
            "RESOURCE_LIMIT_EXCEEDED" if setting == "max_resources" else "SERVICE_LIMIT_EXCEEDED"
        )
    service = PdfGenerator(
        policy=DEMO_MANDATORY_POLICY,
        branding=DEMO_BRANDING,
        input_limits=GuideInputLimits(**{setting: 1}),
    )
    with pytest.raises(GuideGenerationError) as caught:
        service.generate(raw)
    assert caught.value.response.error.code == "GUIDE_INPUT_TOO_LARGE"


@pytest.mark.parametrize(
    "payload,code",
    [
        ({"dataset": {"resources": [{}, {}, {}]}}, "RESOURCE_LIMIT_EXCEEDED"),
        ({"dataset": {"resources": [{"services": [{}, {}, {}]}]}}, "SERVICE_LIMIT_EXCEEDED"),
    ],
)
def test_oversized_raw_arrays_are_rejected_before_schema_error_expansion(
    monkeypatch, payload, code
):
    from app.services import prerequisites

    monkeypatch.setattr(
        prerequisites,
        "validate_generation_request",
        lambda *args: pytest.fail("Count limits must precede expensive schema expansion"),
    )
    with TestClient(configured(max_resources=2, max_services=2)) as client:
        error = envelope(client.post(URL, json=payload), 413, "GUIDE_INPUT_TOO_LARGE")
    assert error["issues"][0]["code"] == code


@pytest.mark.parametrize(
    "field,value", [("longitude", 2.30), ("latitude", 42), ("district", "sants_montjuic")]
)
def test_geography_issues_match_generation_and_use_original_request_indices(
    client, monkeypatch, field, value
):
    raw = load_request("personalized")
    index = next(
        i for i, item in enumerate(raw["dataset"]["resources"]) if item["id"] == "demo-cuesb"
    )
    raw["dataset"]["resources"][index]["location"][field] = value
    error = envelope(client.post(URL, json=raw), 422, "INVALID_GEOGRAPHY")
    assert error["issues"][0]["field"].startswith(f"/dataset/resources/{index}/location")
    service = PdfGenerator(policy=DEMO_MANDATORY_POLICY, branding=DEMO_BRANDING)
    monkeypatch.setattr(
        service._renderer,
        "render",
        lambda *args: pytest.fail("Invalid geography must fail before the renderer"),
    )
    with pytest.raises(GuideGenerationError) as caught:
        service.generate(raw)
    assert caught.value.response.model_dump(mode="json")["error"] == error


def test_invalid_geography_on_excluded_records_does_not_block_selected_guide(client):
    raw = load_request("personalized")
    record = next(item for item in raw["dataset"]["resources"] if item["id"] == "demo-b")
    record["location"]["latitude"] = 42
    assert client.post(URL, json=raw).status_code == 200


def test_unavailable_map_context_uses_a_real_request_pointer(client, monkeypatch):
    raw = load_request("personalized")
    selected = {"demo-a", "demo-c", "demo-sis", "demo-saier", "demo-cuesb"}
    points = [item["location"] for item in raw["dataset"]["resources"] if item["id"] in selected]
    coverage = Bounds(
        min(p["longitude"] for p in points) - 0.000001,
        min(p["latitude"] for p in points) - 0.000001,
        max(p["longitude"] for p in points) + 0.000001,
        max(p["latitude"] for p in points) + 0.000001,
    )
    bundle = replace(load_geography(), coverage=coverage)
    monkeypatch.setattr(maps, "load_geography", lambda: bundle)
    error = envelope(client.post(URL, json=raw), 422, "INVALID_GEOGRAPHY")
    assert error["issues"][0]["field"] == "/dataset/resources"
    assert error["issues"][0]["code"] == "MAP_OUTSIDE_COVERAGE"


def test_missing_policy_is_explicit_503_without_demo_fallback():
    app = create_app(Settings(_env_file=None, environment="test", mandatory_policy=None))
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        envelope(
            client.post(URL, json=load_request("personalized")), 503, "MANDATORY_POLICY_UNAVAILABLE"
        )


def test_explicit_custom_server_policy_takes_precedence_over_demo_setting():
    policy = MandatoryPolicy.model_validate_json(
        DEMO_MANDATORY_POLICY.model_dump_json()
    ).model_copy(update={"policy_id": "custom-server-policy"})
    app = create_app(Settings(_env_file=None, mandatory_policy="demo-v1"), mandatory_policy=policy)
    with TestClient(app) as client:
        assert (
            client.post(URL, json=load_request("personalized")).json()["policyId"]
            == "custom-server-policy"
        )
        raw = load_request("personalized")
        raw["mandatoryPolicy"] = "demo-v1"
        envelope(client.post(URL, json=raw), 422, "INVALID_REQUEST")


def test_missing_geographical_assets_are_503_without_partial_success(client, monkeypatch):
    def missing():
        raise GeographyError("GEOGRAPHY_ASSET_UNAVAILABLE", "Restore bundled geography.")

    monkeypatch.setattr(maps, "load_geography", missing)
    error = envelope(
        client.post(URL, json=load_request("personalized")), 503, "GEOGRAPHY_ASSET_UNAVAILABLE"
    )
    assert error["issues"][0]["field"] == ""


@pytest.mark.parametrize("code", list(ERRORS))
def test_application_error_kinds_map_consistently_to_http(client, monkeypatch, code):
    def fail(*args, **kwargs):
        raise generation_error(code)

    monkeypatch.setattr(guides, "prepare_guide_request", fail)
    kind = ERRORS[code][0].value
    status = {
        "invalid_input": 422,
        "limit": 413,
        "capacity": 503,
        "timeout": 503,
        "dependency": 503,
        "rendering": 500,
    }[kind]
    envelope(client.post(URL, json=load_request("personalized")), status, code)


def test_unexpected_internal_failures_do_not_echo_private_exception_text(monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("PRIVATE_SENTINEL")

    monkeypatch.setattr(guides, "prepare_guide_request", fail)
    with TestClient(configured(), raise_server_exceptions=False) as client:
        envelope(client.post(URL, json=load_request("personalized")), 500, "INTERNAL_ERROR")


def test_http_errors_and_unimplemented_pdf_route_use_same_envelope(client):
    envelope(client.get(URL), 405, "METHOD_NOT_ALLOWED")
    envelope(client.post("/v1/guides/pdf", json=load_request("personalized")), 404, "NOT_FOUND")


def test_openapi_documents_real_request_response_and_error_schemas(client):
    schema = client.get("/openapi.json").json()
    assert set(schema["paths"]) == {URL, "/health"}
    operation = schema["paths"][URL]["post"]
    assert operation["requestBody"]["content"]["application/json"]["schema"]["$ref"].endswith(
        "/GenerateGuideRequest"
    )
    assert set(operation["responses"]) == {"200", "400", "413", "415", "422", "500", "503"}
    assert schema["components"]["schemas"]["GenerateGuideRequest"]["additionalProperties"] is False

    def visit(item):
        if isinstance(item, dict):
            if "$ref" in item:
                target = schema
                for part in item["$ref"].removeprefix("#/").split("/"):
                    target = target[part]
            for value in item.values():
                visit(value)
        elif isinstance(item, list):
            for value in item:
                visit(value)

    visit(schema)


@pytest.mark.parametrize(
    "headers,chunks,expected,reads",
    [
        ([(b"content-length", b"20")], [b"{}"], 413, 0),
        ([], [b"{", b"x" * 8, b"NEVER READ"], 413, 2),
        ([(b"content-length", b"1")], [b"{}"], 400, 1),
        ([(b"content-length", b"-1")], [b"{}"], 400, 0),
        ([(b"content-length", b"+2")], [b"{}"], 400, 0),
        ([(b"content-length", b"PRIVATE_SENTINEL")], [b"{}"], 400, 0),
    ],
)
def test_streamed_limit_and_malformed_lengths_do_not_overconsume(headers, chunks, expected, reads):
    calls = []

    async def receive():
        index = len(calls)
        calls.append(index)
        return {"type": "http.request", "body": chunks[index], "more_body": index < len(chunks) - 1}

    request = Request(
        {
            "type": "http",
            "method": "POST",
            "path": URL,
            "headers": [(b"content-type", b"application/json"), *headers],
            "app": configured(max_request_bytes=8),
        },
        receive=receive,
    )
    with pytest.raises(HttpRequestError) as caught:
        asyncio.run(read_guide_json(request))
    assert caught.value.status == expected
    assert len(calls) == reads
    assert "PRIVATE_SENTINEL" not in str(caught.value)


def test_disconnected_body_is_safe_400():
    async def receive():
        return {"type": "http.disconnect"}

    request = Request(
        {
            "type": "http",
            "method": "POST",
            "path": URL,
            "headers": [(b"content-type", b"application/json")],
            "app": configured(),
        },
        receive=receive,
    )
    with pytest.raises(HttpRequestError) as caught:
        asyncio.run(read_guide_json(request))
    assert caught.value.status == 400
    assert caught.value.response.error.code == "MALFORMED_REQUEST"


def test_fastapi_native_validation_errors_use_safe_common_envelope():
    app = configured()

    @app.post("/test-only")
    def probe(payload: dict, count: int = 1):
        return payload

    @app.get("/test-http-error")
    def http_error_probe():
        raise HTTPException(500, detail="PRIVATE_SENTINEL")

    with TestClient(app) as client:
        envelope(
            client.post("/test-only", content=b"{", headers={"Content-Type": "application/json"}),
            400,
            "MALFORMED_JSON",
        )
        error = envelope(
            client.post("/test-only?count=PRIVATE_SENTINEL", json={}), 422, "INVALID_REQUEST"
        )
        assert error["issues"][0]["field"] == "/query/count"
        envelope(client.get("/test-http-error"), 500, "HTTP_ERROR")


def test_validation_remains_available_with_docs_disabled():
    with TestClient(configured(docs_enabled=False)) as client:
        envelope(client.get("/docs"), 404, "NOT_FOUND")
        envelope(client.get("/openapi.json"), 404, "NOT_FOUND")
        assert client.post(URL, json=load_request("personalized")).status_code == 200


def test_environment_can_explicitly_select_demo_and_configure_limits(monkeypatch):
    monkeypatch.setenv("ARRELS_MANDATORY_POLICY", "demo-v1")
    monkeypatch.setenv("ARRELS_MAX_REQUEST_BYTES", "1000")
    monkeypatch.setenv("ARRELS_MAX_RESOURCES", "40")
    monkeypatch.setenv("ARRELS_MAX_SERVICES", "78")
    settings = Settings(_env_file=None)
    assert (
        settings.mandatory_policy,
        settings.max_request_bytes,
        settings.max_resources,
        settings.max_services,
    ) == ("demo-v1", 1000, 40, 78)
    with TestClient(create_app(settings)) as client:
        envelope(client.post(URL, json=load_request("personalized")), 413, "REQUEST_TOO_LARGE")


@pytest.mark.parametrize(
    "setting,value",
    [
        ("mandatory_policy", "unconfirmed"),
        ("max_request_bytes", 0),
        ("max_resources", -1),
        ("max_services", 0),
    ],
)
def test_invalid_server_policy_and_limits_fail_at_startup(setting, value):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **{setting: value})


def test_raw_policy_dict_is_not_accepted_as_trusted_factory_configuration():
    with pytest.raises(TypeError):
        create_app(Settings(_env_file=None), mandatory_policy={})


def test_shared_preparation_reads_an_explicit_falsey_clock_once():
    class Clock:
        calls = 0

        def __bool__(self):
            return False

        def __call__(self):
            self.calls += 1
            return datetime(2021, 6, 30, 22, 15, tzinfo=UTC)

    clock = Clock()
    prepared = prepare_guide_request(
        load_request("personalized"),
        policy=DEMO_MANDATORY_POLICY,
        limits=GuideInputLimits(),
        clock=clock,
    )
    assert clock.calls == 1
    assert prepared.document.generation_date_label == "01/07/2021"
