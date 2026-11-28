"""Smoke checks for the service contract and local configuration boundary."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app


@pytest.fixture(autouse=True)
def isolate_settings(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for name in [
        "ARRELS_ENVIRONMENT",
        "ARRELS_DOCS_ENABLED",
        "ARRELS_MANDATORY_POLICY",
        "ARRELS_GUIDE_BRANDING",
        "ARRELS_MAX_REQUEST_BYTES",
        "ARRELS_MAX_RESOURCES",
        "ARRELS_MAX_SERVICES",
    ]:
        monkeypatch.delenv(name, raising=False)


def test_health_and_documented_api():
    with TestClient(create_app(Settings(environment="test"))) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"
        assert response.json() == {"status": "ok"}

        docs = client.get("/docs")
        assert docs.status_code == 200
        assert "/openapi.json" in docs.text
        schema = client.get("/openapi.json")
        assert schema.status_code == 200
        assert schema.json()["info"]["title"] == "Arrels Street Guide API"
        assert set(schema.json()["paths"]) == {"/health", "/v1/guides/validate", "/v1/guides/pdf"}
        assert "200" in schema.json()["paths"]["/health"]["get"]["responses"]


def test_environment_overrides_dotenv_and_disables_documentation(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text(
        "ARRELS_ENVIRONMENT=development\nARRELS_DOCS_ENABLED=true\n", encoding="utf-8"
    )
    monkeypatch.setenv("ARRELS_ENVIRONMENT", "test")
    monkeypatch.setenv("ARRELS_DOCS_ENABLED", "false")

    app = create_app()
    assert app.state.settings.environment == "test"
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404


def test_dotenv_is_loaded(tmp_path):
    (tmp_path / ".env").write_text("ARRELS_DOCS_ENABLED=false\n", encoding="utf-8")
    assert Settings().docs_enabled is False


@pytest.mark.parametrize(
    ("name", "value"),
    [("ARRELS_ENVIRONMENT", "production"), ("ARRELS_DOCS_ENABLED", "invalid")],
)
def test_invalid_or_unsupported_configuration_fails(monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError):
        create_app()
