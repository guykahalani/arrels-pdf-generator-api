"""Review T016 over real loopback HTTP using an independent standard-library client."""

import argparse
import json
import threading
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

import uvicorn

from app.core.config import Settings
from app.main import create_app
from scripts.demo_fixtures import load_catalog, load_request


@contextmanager
def running_api(policy, *, app=None):
    app = (
        app
        if app is not None
        else create_app(
            Settings(
                _env_file=None,
                environment="test",
                mandatory_policy=policy,
                max_request_bytes=2_000_000,
                max_resources=200,
                max_services=1000,
            )
        )
    )
    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host="127.0.0.1",
            port=0,
            log_level="error",
            access_log=False,
            timeout_graceful_shutdown=2,
        )
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        deadline = monotonic() + 5
        while not server.started:
            if not thread.is_alive() or monotonic() > deadline:
                raise RuntimeError("Loopback review server did not start")
            sleep(0.01)
        port = server.servers[0].sockets[0].getsockname()[1]
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        if thread.is_alive():
            raise RuntimeError("Loopback review server did not stop")


def post(base, data, media="application/json"):
    request = Request(
        base + "/v1/guides/validate", data=data, method="POST", headers={"Content-Type": media}
    )
    client = build_opener(ProxyHandler({}))
    try:
        response = client.open(request, timeout=20)
    except HTTPError as error:
        response = error
    with response:
        return response.status, json.loads(response.read()), dict(response.headers)


def oversized_headers(base):
    # Exercise early rejection before uploading an oversized body. A client that
    # blindly sends the full body may observe a reset after the server rejects it.
    target = urlsplit(base)
    connection = HTTPConnection(target.hostname, target.port, timeout=20)
    try:
        connection.putrequest("POST", "/v1/guides/validate")
        connection.putheader("Content-Type", "application/json")
        connection.putheader("Content-Length", "2000001")
        connection.putheader("Expect", "100-continue")
        connection.endheaders()
        response = connection.getresponse()
        return response.status, json.loads(response.read())
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/t016-validation"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    reports = []
    with running_api("demo-v1") as base:
        for scenario in load_catalog()["scenarios"]:
            case = scenario["id"]
            data = json.dumps(load_request(case), ensure_ascii=False).encode("utf-8")
            status, body, headers = post(base, data)
            expected = scenario["expected"]
            assert status == (200 if expected["outcome"] == "selection" else 422), case
            if status == 200:
                assert body["valid"] is True and body["policyId"] == "demo-v1"
                assert body["selectedResourceCount"] == len(expected["serviceIdsByResource"])
            else:
                assert body["error"]["code"] == expected["errorCode"]
            (args.output / f"{case}-response.json").write_text(
                json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            if case == "personalized":
                (args.output / "personalized-request.json").write_bytes(data)
            reports.append({"case": case, "httpStatus": status, "fictional": True})
            print(f"{case}: HTTP {status}", flush=True)
        for name, data, media, expected in (
            ("malformed", b'{"PRIVATE_SENTINEL":', "application/json", 400),
            ("unsupported", b"PRIVATE_SENTINEL", "text/plain", 415),
        ):
            status, body, _ = post(base, data, media)
            assert status == expected and "PRIVATE_SENTINEL" not in str(body)
            reports.append({"case": name, "httpStatus": status, "errorCode": body["error"]["code"]})
            print(f"{name}: HTTP {status}", flush=True)
        status, body = oversized_headers(base)
        assert status == 413 and body["error"]["code"] == "REQUEST_TOO_LARGE"
        reports.append(
            {"case": "oversized-header", "httpStatus": status, "errorCode": body["error"]["code"]}
        )
        print("oversized header: HTTP 413", flush=True)
    with running_api(None) as base:
        status, body, _ = post(base, json.dumps(load_request("personalized")).encode())
        assert status == 503 and body["error"]["code"] == "MANDATORY_POLICY_UNAVAILABLE"
        reports.append(
            {"case": "unconfigured", "httpStatus": status, "errorCode": body["error"]["code"]}
        )
        print("unconfigured: HTTP 503", flush=True)
    (args.output / "report.json").write_text(
        json.dumps(reports, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
