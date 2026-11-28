"""PDF transport contract, shared server configuration and fail-closed responses."""

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.main import create_app
from app.rendering.pdf import PdfGenerationLimits
from app.rendering.template import DEMO_BRANDING
from app.services.errors import ERRORS, generation_error
from scripts.demo_fixtures import load_catalog, load_request

URL = "/v1/guides/pdf"
# Controlled renderer output; real PDF validity/content is checked by review_pdf_http.
PDF = b"%PDF-1.7\ncontrolled transport fixture\n%%EOF\n"


@pytest.fixture(autouse=True)
def isolate_environment(monkeypatch):
    for name in (
        "ARRELS_MANDATORY_POLICY",
        "ARRELS_GUIDE_BRANDING",
        "ARRELS_MAX_REQUEST_BYTES",
        "ARRELS_MAX_RESOURCES",
        "ARRELS_MAX_SERVICES",
    ):
        monkeypatch.delenv(name, raising=False)


def configured(**overrides):
    return create_app(
        Settings(
            _env_file=None,
            environment="test",
            mandatory_policy="demo-v1",
            guide_branding="demo-v1",
            **overrides,
        )
    )


def assert_error(response, status, code):
    assert response.status_code == status
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == "no-store"
    assert "content-disposition" not in response.headers
    assert response.json()["error"]["code"] == code
    assert "PRIVATE_SENTINEL" not in response.text
    assert not response.content.startswith(b"%PDF-")
    return response.json()["error"]


@pytest.mark.parametrize("case", ["full", "personalized", "no-matches"])
def test_download_uses_shared_pipeline_and_returns_exact_binary_attachment(monkeypatch, case):
    app = configured()
    seen = []

    def render(document, branding):
        seen.append(document)
        assert branding == DEMO_BRANDING
        return PDF

    monkeypatch.setattr(app.state.pdf_generator._renderer, "render", render)
    expected = next(item for item in load_catalog()["scenarios"] if item["id"] == case)["expected"]
    with TestClient(app) as client:
        response = client.post(URL, json=load_request(case))
    assert response.status_code == 200
    assert response.content == PDF
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == 'attachment; filename="arrels-guide.pdf"'
    assert response.headers["content-length"] == str(len(PDF))
    assert response.headers["cache-control"] == "no-store"
    assert len(seen) == 1
    assert {item.resource_id for item in seen[0].locations} == set(expected["serviceIdsByResource"])


@pytest.mark.parametrize(
    "scenario",
    [item for item in load_catalog()["scenarios"] if item["expected"]["outcome"] != "selection"],
    ids=lambda item: item["id"],
)
def test_invalid_input_cannot_reach_renderer(monkeypatch, scenario):
    app = configured()
    monkeypatch.setattr(
        app.state.pdf_generator._renderer,
        "render",
        lambda *args: pytest.fail("Invalid input reached PDF rendering"),
    )
    with TestClient(app) as client:
        error = assert_error(
            client.post(URL, json=load_request(scenario["id"])),
            422,
            scenario["expected"]["errorCode"],
        )
    assert error["issues"]


def test_invalid_mandatory_map_cannot_return_incomplete_success(monkeypatch):
    app = configured()
    monkeypatch.setattr(
        app.state.pdf_generator._renderer,
        "render",
        lambda *args: pytest.fail("Invalid map reached rendering"),
    )
    raw = load_request("personalized")
    index = next(
        i for i, item in enumerate(raw["dataset"]["resources"]) if item["id"] == "demo-cuesb"
    )
    raw["dataset"]["resources"][index]["location"]["latitude"] = 42
    with TestClient(app) as client:
        error = assert_error(client.post(URL, json=raw), 422, "INVALID_GEOGRAPHY")
    assert error["issues"][0]["field"].startswith(f"/dataset/resources/{index}/location")


@pytest.mark.parametrize("code", list(ERRORS))
def test_typed_pipeline_failures_return_json_without_attachment(monkeypatch, code):
    app = configured()

    def fail(*args):
        raise generation_error(code)

    monkeypatch.setattr(app.state.pdf_generator._renderer, "render", fail)
    status = {
        "invalid_input": 422,
        "limit": 413,
        "capacity": 503,
        "timeout": 503,
        "dependency": 503,
        "rendering": 500,
    }[ERRORS[code][0].value]
    with TestClient(app) as client:
        assert_error(client.post(URL, json=load_request("personalized")), status, code)


def test_unexpected_renderer_fault_does_not_echo_private_details(monkeypatch):
    app = configured()

    def fail(*args):
        raise RuntimeError("PRIVATE_SENTINEL")

    monkeypatch.setattr(app.state.pdf_generator._renderer, "render", fail)
    with TestClient(app) as client:
        assert_error(client.post(URL, json=load_request("personalized")), 500, "PDF_RENDER_FAILED")


@pytest.mark.parametrize("setting", ["max_resources", "max_services", "max_request_bytes"])
def test_pdf_uses_configured_http_and_whole_snapshot_limits(monkeypatch, setting):
    app = configured(**{setting: 1})
    monkeypatch.setattr(
        app.state.pdf_generator._renderer,
        "render",
        lambda *args: pytest.fail("Oversized input reached rendering"),
    )
    assert app.state.pdf_generator.input_limits is app.state.guide_input_limits
    with TestClient(app) as client:
        assert_error(
            client.post(URL, json=load_request("personalized")),
            413,
            "REQUEST_TOO_LARGE" if setting == "max_request_bytes" else "GUIDE_INPUT_TOO_LARGE",
        )


@pytest.mark.parametrize(
    "body,media,status,code",
    [
        (b'{"PRIVATE_SENTINEL":', "application/json", 400, "MALFORMED_JSON"),
        (b"PRIVATE_SENTINEL", "text/plain", 415, "UNSUPPORTED_MEDIA_TYPE"),
    ],
)
def test_pdf_uses_bounded_json_decoder(body, media, status, code):
    with TestClient(configured()) as client:
        assert_error(client.post(URL, content=body, headers={"Content-Type": media}), status, code)


@pytest.mark.parametrize(
    "policy,branding,code",
    [
        (None, "demo-v1", "MANDATORY_POLICY_UNAVAILABLE"),
        ("demo-v1", None, "PDF_BRANDING_UNAVAILABLE"),
    ],
)
def test_pdf_requires_explicit_server_policy_and_branding(policy, branding, code):
    app = create_app(Settings(_env_file=None, mandatory_policy=policy, guide_branding=branding))
    with TestClient(app) as client:
        assert_error(client.post(URL, json=load_request("personalized")), 503, code)
        if policy:
            assert (
                client.post("/v1/guides/validate", json=load_request("personalized")).status_code
                == 200
            )


def test_factory_honors_custom_server_configuration_and_rejects_raw_dicts():
    policy = DEMO_MANDATORY_POLICY.model_copy(update={"policy_id": "server-policy"})
    branding = DEMO_BRANDING.model_copy(update={"name": "Server branding"})
    limits = PdfGenerationLimits(max_concurrent=1)
    app = create_app(
        Settings(_env_file=None, mandatory_policy="demo-v1", guide_branding="demo-v1"),
        mandatory_policy=policy,
        guide_branding=branding,
        pdf_limits=limits,
    )
    assert app.state.pdf_generator.policy is policy
    assert app.state.pdf_generator.branding is branding
    assert app.state.pdf_generator.limits is limits
    for key in ("guide_branding", "pdf_limits"):
        with pytest.raises(TypeError):
            create_app(Settings(_env_file=None), **{key: {}})
    with pytest.raises(ValidationError):
        Settings(_env_file=None, guide_branding="unconfirmed")


def test_environment_selects_demo_branding_and_docs_can_be_disabled(monkeypatch):
    monkeypatch.setenv("ARRELS_MANDATORY_POLICY", "demo-v1")
    monkeypatch.setenv("ARRELS_GUIDE_BRANDING", "demo-v1")
    app = create_app(Settings(_env_file=None, docs_enabled=False))
    monkeypatch.setattr(app.state.pdf_generator._renderer, "render", lambda *args: PDF)
    with TestClient(app) as client:
        assert client.get("/docs").status_code == 404
        assert client.post(URL, json=load_request("personalized")).content == PDF


def test_one_shared_generator_bounds_parallel_requests_without_blocking_event_loop(monkeypatch):
    app = create_app(
        Settings(_env_file=None, mandatory_policy="demo-v1", guide_branding="demo-v1"),
        pdf_limits=PdfGenerationLimits(max_concurrent=1),
    )
    entered, release = threading.Event(), threading.Event()

    def hold(*args):
        entered.set()
        assert release.wait(10)
        return PDF

    monkeypatch.setattr(app.state.pdf_generator._renderer, "render", hold)
    with TestClient(app) as client, ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(client.post, URL, json=load_request("personalized"))
        try:
            assert entered.wait(5)
            assert client.get("/health").status_code == 200
            assert_error(
                client.post(URL, json=load_request("personalized")), 503, "PDF_CAPACITY_EXCEEDED"
            )
            assert (
                client.post("/v1/guides/validate", json=load_request("personalized")).status_code
                == 200
            )
        finally:
            release.set()
        assert first.result(timeout=5).content == PDF
        assert client.post(URL, json=load_request("personalized")).content == PDF


def test_openapi_describes_same_canonical_request_and_binary_success():
    with TestClient(configured()) as client:
        schema = client.get("/openapi.json").json()
    operation = schema["paths"][URL]["post"]
    assert operation["requestBody"] == schema["paths"]["/v1/guides/validate"]["post"]["requestBody"]
    assert set(operation["responses"]) == {"200", "400", "413", "415", "422", "500", "503"}
    assert operation["responses"]["200"]["content"] == {
        "application/pdf": {"schema": {"type": "string", "format": "binary"}}
    }
    for code in (400, 413, 415, 422, 500, 503):
        assert operation["responses"][str(code)]["content"]["application/json"]["schema"][
            "$ref"
        ].endswith("/ErrorResponse")
