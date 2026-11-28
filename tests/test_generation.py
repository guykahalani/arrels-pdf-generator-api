"""Pipeline rules plus real subprocess bounds, process-tree cleanup and safe failures."""

import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import psutil
import pytest
from pydantic import ValidationError

from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.models.document import GuideDocument
from app.rendering.pdf import IsolatedPdfRenderer, PdfGenerationLimits
from app.rendering.template import DEMO_BRANDING
from app.services.errors import GenerationErrorKind, GuideGenerationError
from app.services.generation import PdfGenerator
from scripts.demo_fixtures import load_catalog, load_request

STUB = Path(__file__).parent / "fixtures/pdf_worker_stub.py"
INSTANT = datetime(2026, 11, 28, 12, tzinfo=UTC)


class StubRenderer(IsolatedPdfRenderer):
    mode = "success"

    def __init__(self, limits, audit):
        super().__init__(limits)
        self.audit = audit

    def _command(self, directory):
        return [sys.executable, str(STUB), str(directory), self.mode, str(self.audit)]


@pytest.fixture
def generator(tmp_path):
    jobs = tmp_path / "jobs"
    jobs.mkdir()
    limits = PdfGenerationLimits(
        temp_root=jobs, render_timeout_seconds=2.0, cleanup_timeout_seconds=2.0
    )
    service = PdfGenerator(
        policy=DEMO_MANDATORY_POLICY, branding=DEMO_BRANDING, limits=limits, clock=lambda: INSTANT
    )
    service._renderer = StubRenderer(limits, tmp_path / "audit.json")
    return service


@pytest.mark.parametrize("case", load_catalog()["scenarios"], ids=lambda case: case["id"])
def test_pipeline_checks_policy_and_selects_public_document_before_rendering(generator, case):
    raw = load_request(case["id"])
    original = json.dumps(raw, ensure_ascii=False)
    expected = case["expected"]
    if expected["outcome"] == "selection":
        data = generator.generate(raw)
        assert data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF")
        snapshot = json.loads(generator._renderer.audit.read_text())["document"]
        document = GuideDocument.model_validate_json(json.dumps(snapshot))
        selected = {
            entry.resource_id: set() for section in document.sections for entry in section.entries
        }
        for section in document.sections:
            for entry in section.entries:
                selected[entry.resource_id].update(service.id for service in entry.services)
        assert selected == {
            key: set(value) for key, value in expected["serviceIdsByResource"].items()
        }
        assert document.generation_date_label == "28/11/2026"
        assert bool(document.no_matches_notice) == expected["noMatchingServicesNotice"]
    else:
        with pytest.raises(GuideGenerationError) as caught:
            generator.generate(raw)
        assert caught.value.kind == GenerationErrorKind.INVALID_INPUT
        assert caught.value.response.error.code == expected["errorCode"]
        assert not generator._renderer.audit.exists()
    assert not list(generator.limits.temp_root.iterdir())
    assert json.dumps(raw, ensure_ascii=False) == original


@pytest.mark.parametrize(
    "mode,code",
    [
        ("crash", "PDF_RENDER_FAILED"),
        ("bad-status", "PDF_RENDER_FAILED"),
        ("missing", "PDF_OUTPUT_INVALID"),
        ("truncated", "PDF_OUTPUT_INVALID"),
        ("dependency", "PDF_DEPENDENCY_UNAVAILABLE"),
    ],
)
def test_worker_failures_are_safe_clean_and_release_capacity(generator, mode, code, capsys):
    generator._renderer.mode = mode
    with pytest.raises(GuideGenerationError) as caught:
        generator.generate(load_request("personalized"))
    assert caught.value.response.error.code == code
    assert "PRIVATE_FAILURE_SENTINEL" not in str(caught.value)
    assert "PRIVATE_FAILURE_SENTINEL" not in str(capsys.readouterr())
    assert not list(generator.limits.temp_root.iterdir())
    generator._renderer.mode = "success"
    assert generator.generate(load_request("personalized")).startswith(b"%PDF-")


def test_timeout_kills_worker_and_detached_child_cleans_partial_files_and_allows_retry(generator):
    generator._renderer = StubRenderer(
        generator.limits.model_copy(update={"render_timeout_seconds": 0.5}),
        generator._renderer.audit,
    )
    generator._renderer.mode = "hang"
    with pytest.raises(GuideGenerationError) as caught:
        generator.generate(load_request("personalized"))
    assert caught.value.kind == GenerationErrorKind.TIMEOUT
    audit = json.loads(generator._renderer.audit.read_text())
    for pid in (audit["pid"], audit["child"]):
        assert not psutil.pid_exists(pid) or psutil.Process(pid).status() == psutil.STATUS_ZOMBIE
    assert not list(generator.limits.temp_root.iterdir())
    generator._renderer.mode = "success"
    assert generator.generate(load_request("personalized")).startswith(b"%PDF-")


def test_worker_location_issues_reference_original_canonical_resource_indices(generator):
    generator._renderer.mode = "invalid-geography"
    raw = load_request("personalized")
    index = next(i for i, item in enumerate(raw["dataset"]["resources"]) if item["id"] == "demo-a")
    with pytest.raises(GuideGenerationError) as caught:
        generator.generate(raw)
    assert (
        caught.value.response.error.issues[0].field
        == f"/dataset/resources/{index}/location/district"
    )


@pytest.mark.parametrize("which", ["input", "output"])
def test_ipc_and_output_limits_fail_without_leaving_artifacts(generator, which):
    limits = generator.limits.model_copy(
        update={"max_document_bytes" if which == "input" else "max_pdf_bytes": 1024}
    )
    generator._renderer = StubRenderer(limits, generator._renderer.audit)
    generator._renderer.mode = "oversized"
    with pytest.raises(GuideGenerationError) as caught:
        generator.generate(load_request("personalized"))
    assert caught.value.response.error.code == (
        "PDF_INPUT_TOO_LARGE" if which == "input" else "PDF_OUTPUT_TOO_LARGE"
    )
    assert not list(generator.limits.temp_root.iterdir())


def test_capacity_is_shared_across_threads_with_no_waiting_queue(generator, monkeypatch):
    barrier = threading.Barrier(3)
    release = threading.Event()

    def hold(document, branding):
        barrier.wait(timeout=3)
        assert release.wait(timeout=3)
        return b"%PDF-stub\n%%EOF"

    monkeypatch.setattr(generator._renderer, "render", hold)
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(generator.generate, load_request("personalized")) for _ in range(2)
        ]
        barrier.wait(timeout=3)
        try:
            with pytest.raises(GuideGenerationError) as caught:
                generator.generate(load_request("personalized"))
            assert caught.value.kind == GenerationErrorKind.CAPACITY
        finally:
            release.set()
        assert all(future.result().startswith(b"%PDF-") for future in futures)


def test_unexpected_composition_failure_is_safe_and_releases_slot(generator):
    generator.clock = lambda: "PRIVATE_CLOCK_SENTINEL"
    with pytest.raises(GuideGenerationError) as caught:
        generator.generate(load_request("personalized"))
    assert caught.value.response.error.code == "PDF_RENDER_FAILED"
    assert "PRIVATE_CLOCK_SENTINEL" not in str(caught.value)
    generator.clock = lambda: INSTANT
    assert generator.generate(load_request("personalized")).startswith(b"%PDF-")


def test_unavailable_temporary_storage_does_not_disclose_paths(generator, tmp_path):
    generator._renderer = StubRenderer(
        generator.limits.model_copy(update={"temp_root": tmp_path / "PRIVATE_MISSING_DIRECTORY"}),
        generator._renderer.audit,
    )
    with pytest.raises(GuideGenerationError) as caught:
        generator.generate(load_request("personalized"))
    assert caught.value.response.error.code == "PDF_STORAGE_UNAVAILABLE"
    assert "PRIVATE_MISSING_DIRECTORY" not in str(caught.value)


@pytest.mark.parametrize(
    "field,value",
    [
        ("render_timeout_seconds", 0.0),
        ("render_timeout_seconds", float("nan")),
        ("cleanup_timeout_seconds", -1.0),
        ("max_concurrent", 0),
        ("max_concurrent", True),
        ("max_pdf_bytes", 10),
    ],
)
def test_invalid_server_limits_are_rejected(field, value):
    with pytest.raises(ValidationError):
        PdfGenerationLimits(**{field: value})


def test_policy_branding_and_limits_are_explicit_server_configuration():
    for options in [
        dict(policy={}, branding=DEMO_BRANDING),
        dict(policy=DEMO_MANDATORY_POLICY, branding={}),
        dict(policy=DEMO_MANDATORY_POLICY, branding=DEMO_BRANDING, limits={}),
    ]:
        with pytest.raises(TypeError):
            PdfGenerator(**options)


def test_launch_failure_is_safe_and_cleans_job_directory(generator, monkeypatch):
    monkeypatch.setattr(
        generator._renderer, "_command", lambda directory: ["/MISSING_PRIVATE_RENDERER"]
    )
    with pytest.raises(GuideGenerationError) as caught:
        generator.generate(load_request("personalized"))
    assert caught.value.response.error.code == "PDF_DEPENDENCY_UNAVAILABLE"
    assert "PRIVATE_RENDERER" not in str(caught.value)
    assert not list(generator.limits.temp_root.iterdir())


def test_cleanup_failure_disables_the_renderer_and_never_returns_pdf(generator, monkeypatch):
    from app.rendering import pdf

    monkeypatch.setattr(pdf, "_stop_tree", lambda *args: False)
    with pytest.raises(GuideGenerationError) as caught:
        generator.generate(load_request("personalized"))
    assert caught.value.response.error.code == "PDF_CLEANUP_FAILED"
    assert not generator._renderer.healthy
    first = generator._renderer.audit.read_bytes()
    with pytest.raises(GuideGenerationError):
        generator.generate(load_request("personalized"))
    assert generator._renderer.audit.read_bytes() == first
    assert not list(generator.limits.temp_root.iterdir())
