"""Exercise T015's actual canonical-request-to-PDF operation with fictional data."""

import argparse
import json
import sys
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic

import psutil

from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.rendering import pdf
from app.rendering.pdf import IsolatedPdfRenderer, PdfGenerationLimits
from app.rendering.template import DEMO_BRANDING
from app.services.errors import GuideGenerationError
from app.services.generation import PdfGenerator
from scripts.demo_fixtures import load_catalog, load_request
from scripts.review_maps import ROOT
from scripts.review_template import compact

INSTANT = datetime(2026, 11, 28, 12, tzinfo=UTC)
CASES = ("personalized", "full", "no-matches", "mixed-eligibility", "long-content")


@contextmanager
def observed_workers():
    original, observed = pdf._remember_tree, {}

    def capture(root, known):
        original(root, known)
        for identity, process in known.items():
            try:
                observed[identity] = (process, process.name())
            except psutil.NoSuchProcess:
                pass

    pdf._remember_tree = capture
    try:
        yield observed
    finally:
        pdf._remember_tree = original


def assert_stopped(observed):
    for process, _ in observed.values():
        try:
            if process.is_running() and process.status() != psutil.STATUS_ZOMBIE:
                raise ValueError("A rendering descendant survived job cleanup")
        except psutil.NoSuchProcess:
            pass


def generator(limits):
    return PdfGenerator(
        policy=DEMO_MANDATORY_POLICY, branding=DEMO_BRANDING, limits=limits, clock=lambda: INSTANT
    )


def inspect_pdf(data, raw, case):
    import io

    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    text = compact("\n".join(page.extract_text() for page in reader.pages))
    scenario = next(item for item in load_catalog()["scenarios"] if item["id"] == case)
    selected = scenario["expected"]["serviceIdsByResource"]
    for resource in raw["dataset"]["resources"]:
        if resource["id"] not in selected:
            continue
        for value in (resource["name"], resource["location"]["address"]):
            if compact(value) not in text:
                raise ValueError("A selected resource detail is absent from the PDF")
        for service in resource["services"]:
            if service["id"] in selected[resource["id"]]:
                for value in (service["schedule"], service.get("accessConditions")):
                    if value is not None and compact(value) not in text:
                        raise ValueError("A selected schedule/access condition is absent")
    if "28/11/2026" not in text:
        raise ValueError("Generation date absent")
    for index, page in enumerate(reader.pages, start=1):
        content = compact(page.extract_text())
        if compact(f"Página {index} de {len(reader.pages)}") not in content:
            raise ValueError("Incorrect page counter")
        if page.images:
            raise ValueError("Map output should remain vector")
    if (
        scenario["expected"]["noMatchingServicesNotice"]
        and "Nosehanencontradoservicios" not in text
    ):
        raise ValueError("No-match notice absent")
    return {"pages": len(reader.pages), "requiredDetailsPresent": True, "vectorOutput": True}


class HangingBrowserRenderer(IsolatedPdfRenderer):
    def _command(self, directory):
        return [
            sys.executable,
            str(ROOT / "tests/fixtures/hanging_browser_worker.py"),
            str(directory),
        ]


def failure_checks(limits):
    results = []
    modes = ("geography", "missing-browser", "timeout")
    for mode in modes:
        raw = load_request("personalized")
        current_limits = limits
        expected = {
            "geography": "INVALID_GEOGRAPHY",
            "missing-browser": "PDF_DEPENDENCY_UNAVAILABLE",
            "timeout": "PDF_TIMEOUT",
        }[mode]
        if mode == "geography":
            resource = next(item for item in raw["dataset"]["resources"] if item["id"] == "demo-a")
            resource["location"]["longitude"] = 2.30
        if mode == "missing-browser":
            current_limits = limits.model_copy(
                update={"browser_cache": limits.temp_root / "missing-browser-cache"}
            )
        if mode == "timeout":
            current_limits = limits.model_copy(update={"render_timeout_seconds": 3.0})
        service = generator(current_limits)
        if mode == "timeout":
            service._renderer = HangingBrowserRenderer(current_limits)
        with observed_workers() as observed:
            try:
                service.generate(raw)
            except GuideGenerationError as error:
                if error.response.error.code != expected:
                    raise
            else:
                raise ValueError("Failure probe unexpectedly returned a PDF")
        assert_stopped(observed)
        if list(limits.temp_root.iterdir()):
            raise ValueError("Failure left temporary rendering files")
        chrome = [
            name
            for _, name in observed.values()
            if "chrome" in name.lower() or "chromium" in name.lower()
        ]
        if mode == "timeout" and not chrome:
            raise ValueError("Timeout probe did not reach a running Chromium process")
        results.append(
            {
                "mode": mode,
                "code": expected,
                "observedProcesses": len(observed),
                "chromiumObserved": bool(chrome),
                "allStopped": True,
                "temporaryFilesRemaining": 0,
            }
        )
        print(f"Verified {mode}: {expected}", flush=True)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/t015-pipeline"))
    parser.add_argument("--case", action="append", choices=CASES)
    parser.add_argument("--browser-cache", type=Path, default=ROOT / ".cache/ms-playwright")
    parser.add_argument("--check-failures", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    jobs = args.output / "jobs"
    jobs.mkdir(exist_ok=True)
    limits = PdfGenerationLimits(browser_cache=args.browser_cache, temp_root=jobs)
    service = generator(limits)
    reports = []
    for case in args.case or CASES:
        raw = load_request(case)
        raw.setdefault("options", {})["colorMode"] = "monochrome"
        started = monotonic()
        with observed_workers() as observed:
            data = service.generate(raw)
        seconds = monotonic() - started
        assert_stopped(observed)
        if list(jobs.iterdir()):
            raise ValueError("Successful generation left temporary artifacts")
        (args.output / f"{case}.pdf").write_bytes(data)  # Explicit fictional review export only.
        checks = inspect_pdf(data, raw, case)
        reports.append(
            {
                "case": case,
                "fictional": True,
                "bytes": len(data),
                "seconds": seconds,
                "allWorkersStopped": True,
                "temporaryFilesRemaining": 0,
                **checks,
            }
        )
        print(f"{case}: {checks['pages']} pages, {len(data)} bytes, {seconds:.2f}s", flush=True)
    failures = failure_checks(limits) if args.check_failures else []
    (args.output / "report.json").write_text(
        json.dumps({"generation": reports, "failures": failures}, ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
