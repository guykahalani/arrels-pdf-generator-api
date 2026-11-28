"""Synchronous, killable renderer with private per-job storage and bounded output."""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Annotated

import psutil
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.models.diagnostics import Diagnostic
from app.models.document import GuideDocument
from app.rendering.template import GuideBranding
from app.services.errors import ERRORS, GuideGenerationError, generation_error


class PdfGenerationLimits(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True, allow_inf_nan=False)

    render_timeout_seconds: Annotated[float, Field(gt=0, le=300)] = 30.0
    cleanup_timeout_seconds: Annotated[float, Field(gt=0, le=30)] = 5.0
    max_concurrent: Annotated[int, Field(ge=1, le=32)] = 2
    max_document_bytes: Annotated[int, Field(ge=1024)] = 4_000_000
    max_pdf_bytes: Annotated[int, Field(ge=1024)] = 20_000_000
    temp_root: Path | None = None
    browser_cache: Path | None = None


def _remember_tree(root, known):
    for parent in [root, *tuple(known.values())]:
        try:
            for child in parent.children(recursive=True):
                known[(child.pid, child.create_time())] = child
        except psutil.NoSuchProcess:
            continue


def _stop_tree(process, root, known, timeout):
    """Freeze the trusted worker tree before terminating detached Chromium descendants."""
    deadline = time.monotonic() + timeout
    try:
        known[(root.pid, root.create_time())] = root
        while time.monotonic() < deadline:
            before = len(known)
            _remember_tree(root, known)
            for child in tuple(known.values()):
                try:
                    child.suspend()
                except psutil.NoSuchProcess:
                    pass
            _remember_tree(root, known)
            if len(known) == before:
                break
        for child in reversed(tuple(known.values())):
            try:
                child.kill()  # psutil checks PID identity before sending the signal.
            except psutil.NoSuchProcess:
                pass
        process.wait(timeout=max(0.01, deadline - time.monotonic()))
        _, alive = psutil.wait_procs(
            list(known.values()), timeout=max(0, deadline - time.monotonic())
        )
        for child in alive:
            try:
                if child.is_running() and child.status() != psutil.STATUS_ZOMBIE:
                    return False
            except psutil.NoSuchProcess:
                pass
        return True
    except psutil.Error, OSError, subprocess.TimeoutExpired:
        return False


def _pdf_bytes(path: Path, maximum: int) -> bytes:
    try:
        if path.stat().st_size > maximum:
            raise generation_error("PDF_OUTPUT_TOO_LARGE")
        with path.open("rb") as file:
            data = file.read(maximum + 1)
    except OSError:
        raise generation_error("PDF_OUTPUT_INVALID") from None
    if len(data) > maximum:
        raise generation_error("PDF_OUTPUT_TOO_LARGE")
    if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
        raise generation_error("PDF_OUTPUT_INVALID")
    return data


class IsolatedPdfRenderer:
    def __init__(self, limits: PdfGenerationLimits):
        self.limits = limits
        self.healthy = True

    def _command(self, directory: Path) -> list[str]:
        return [sys.executable, "-m", "app.rendering.pdf_worker", str(directory)]

    def _run(self, directory, payload):
        limits = self.limits
        env = {
            **os.environ,
            "TMPDIR": str(directory),
            "TMP": str(directory),
            "TEMP": str(directory),
        }
        if limits.browser_cache is not None:
            env["PLAYWRIGHT_BROWSERS_PATH"] = str(limits.browser_cache.resolve())
        process = None
        root = None
        known = {}
        try:
            process = subprocess.Popen(
                self._command(directory),
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=env,
                start_new_session=os.name == "posix",
            )
            root = psutil.Process(process.pid)
            known[(root.pid, root.create_time())] = root
            deadline = time.monotonic() + limits.render_timeout_seconds
            first = True
            while True:
                _remember_tree(root, known)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise generation_error("PDF_TIMEOUT")
                try:
                    process.communicate(
                        input=payload if first else None, timeout=min(0.1, remaining)
                    )
                    break
                except subprocess.TimeoutExpired:
                    first = False
            if process.returncode != 0:
                raise generation_error("PDF_RENDER_FAILED")
        except OSError, psutil.Error:
            raise generation_error("PDF_DEPENDENCY_UNAVAILABLE") from None
        finally:
            if process is not None:
                try:
                    clean = root is not None and _stop_tree(
                        process, root, known, limits.cleanup_timeout_seconds
                    )
                    if not clean:
                        self.healthy = False
                        try:
                            process.kill()
                            process.wait(timeout=limits.cleanup_timeout_seconds)
                        except OSError, subprocess.TimeoutExpired:
                            pass
                        raise generation_error("PDF_CLEANUP_FAILED") from None
                finally:
                    if process.stdin:
                        process.stdin.close()

    def render(self, document: GuideDocument, branding: GuideBranding) -> bytes:
        if not self.healthy:
            raise generation_error("PDF_CLEANUP_FAILED")
        payload = json.dumps(
            {
                "document": document.model_dump_json(),
                "branding": branding.model_dump_json(),
                "max_pdf_bytes": self.limits.max_pdf_bytes,
                "browser_timeout_ms": max(1, int(self.limits.render_timeout_seconds * 1000)),
            }
        ).encode("utf-8")
        if len(payload) > self.limits.max_document_bytes:
            raise generation_error("PDF_INPUT_TOO_LARGE")
        try:
            with tempfile.TemporaryDirectory(
                prefix="arrels-pdf-", dir=self.limits.temp_root
            ) as temporary:
                directory = Path(temporary).resolve()
                self._run(directory, payload)
                try:
                    status_file = directory / "status.json"
                    if status_file.stat().st_size > 64_000:
                        raise ValueError("Oversized internal result")
                    status = json.loads(status_file.read_text(encoding="utf-8"))
                    if status == {"ok": True}:
                        return _pdf_bytes(directory / "guide.pdf", self.limits.max_pdf_bytes)
                    if status["code"] not in ERRORS:
                        raise ValueError("Unknown worker result")
                    issues = [Diagnostic.model_validate(item) for item in status.get("issues", [])]
                except OSError, ValueError, KeyError, TypeError, ValidationError:
                    raise generation_error("PDF_RENDER_FAILED") from None
                raise generation_error(status["code"], issues)
        except GuideGenerationError:
            raise
        except OSError:
            self.healthy = False
            raise generation_error("PDF_STORAGE_UNAVAILABLE") from None
