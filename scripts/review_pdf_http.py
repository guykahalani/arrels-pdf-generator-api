"""Download and inspect fictional T017 PDFs using an independent HTTP client."""

import argparse
import json
from pathlib import Path
from time import monotonic
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

from app.core.config import Settings
from app.main import create_app
from app.rendering.pdf import PdfGenerationLimits
from scripts.demo_fixtures import load_request
from scripts.review_generation import INSTANT, assert_stopped, inspect_pdf, observed_workers
from scripts.review_maps import ROOT
from scripts.review_validation import running_api


def post(base, raw):
    data = json.dumps(raw, ensure_ascii=False).encode("utf-8")
    request = Request(
        base + "/v1/guides/pdf",
        data=data,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        response = build_opener(ProxyHandler({})).open(request, timeout=60)
    except HTTPError as error:
        response = error
    with response:
        return response.status, response.read(), response.headers


def configured(limits):
    app = create_app(
        Settings(
            _env_file=None,
            environment="test",
            mandatory_policy="demo-v1",
            guide_branding="demo-v1",
            max_request_bytes=2_000_000,
            max_resources=200,
            max_services=1000,
        ),
        pdf_limits=limits,
    )
    app.state.pdf_generator.clock = lambda: INSTANT
    return app


def check_error(base, raw, status, code):
    actual, data, headers = post(base, raw)
    assert actual == status, (actual, data)
    assert headers["Content-Type"] == "application/json"
    assert headers["Cache-Control"] == "no-store"
    assert "Content-Disposition" not in headers
    body = json.loads(data)
    assert body["error"]["code"] == code, body
    assert "PRIVATE_SENTINEL" not in data.decode()
    return {"httpStatus": actual, "errorCode": code, "noPdfReturned": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/t017-pdf-http"))
    parser.add_argument("--browser-cache", type=Path, default=ROOT / ".cache/ms-playwright")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    jobs = args.output / "jobs"
    jobs.mkdir(exist_ok=True)
    limits = PdfGenerationLimits(browser_cache=args.browser_cache, temp_root=jobs)
    reports = []
    with running_api("demo-v1", app=configured(limits)) as base:
        for case in ("personalized", "full"):
            raw = load_request(case)
            raw.setdefault("options", {})["colorMode"] = "monochrome"
            started = monotonic()
            with observed_workers() as observed:
                status, data, headers = post(base, raw)
            assert status == 200, (status, data)
            assert headers["Content-Type"] == "application/pdf"
            assert headers["Content-Disposition"] == 'attachment; filename="arrels-guide.pdf"'
            assert headers["Content-Length"] == str(len(data))
            assert headers["Cache-Control"] == "no-store"
            checks = inspect_pdf(data, raw, case)
            assert_stopped(observed)
            assert not list(jobs.iterdir()), "Rendering left job files"
            # Explicit fictional review export; the API itself does not retain PDFs.
            (args.output / f"{case}.pdf").write_bytes(data)
            reports.append(
                {
                    "case": case,
                    "fictional": True,
                    "httpStatus": status,
                    "bytes": len(data),
                    "seconds": monotonic() - started,
                    "allWorkersStopped": True,
                    "temporaryFilesRemaining": 0,
                    **checks,
                }
            )
            print(f"{case}: HTTP {status}, {checks['pages']} pages, {len(data)} bytes", flush=True)
        reports.append(
            {
                "case": "missing-mandatory",
                **check_error(
                    base, load_request("missing-mandatory"), 422, "MISSING_SOCIAL_SERVICES"
                ),
            }
        )
        raw = load_request("personalized")
        resource = next(item for item in raw["dataset"]["resources"] if item["id"] == "demo-cuesb")
        resource["location"]["latitude"] = 42
        reports.append(
            {"case": "mandatory-map-failure", **check_error(base, raw, 422, "INVALID_GEOGRAPHY")}
        )
    missing = limits.model_copy(update={"browser_cache": jobs / "missing-browser-cache"})
    with running_api("demo-v1", app=configured(missing)) as base:
        with observed_workers() as observed:
            reports.append(
                {
                    "case": "missing-browser",
                    **check_error(
                        base, load_request("personalized"), 503, "PDF_DEPENDENCY_UNAVAILABLE"
                    ),
                }
            )
        assert_stopped(observed)
        assert not list(jobs.iterdir()), "Failed generation left job files"
    (args.output / "report.json").write_text(
        json.dumps(reports, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "Missing mandatory input, mandatory map failure and missing browser: safe JSON errors",
        flush=True,
    )


if __name__ == "__main__":
    main()
