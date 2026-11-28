"""Controlled subprocess fixture for real deadlines/files/children without Chromium."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

directory, mode, audit = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
envelope = json.load(sys.stdin)
document = json.loads(envelope["document"])
assert "organizationId" not in envelope["document"]
assert "publicationStatus" not in envelope["document"]
audit.write_text(json.dumps({"pid": os.getpid(), "document": document}))
if mode == "hang":
    child = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(120)"], start_new_session=True
    )
    audit.write_text(json.dumps({"pid": os.getpid(), "child": child.pid}))
    (directory / "partial.pdf").write_bytes(b"partial guide")
    time.sleep(120)
elif mode == "crash":
    print("PRIVATE_FAILURE_SENTINEL", file=sys.stderr)
    sys.exit(2)
elif mode == "bad-status":
    (directory / "status.json").write_text('{"code":"PRIVATE_FAILURE_SENTINEL"}')
elif mode == "invalid-geography":
    (directory / "status.json").write_text(
        json.dumps(
            {
                "code": "INVALID_GEOGRAPHY",
                "issues": [
                    {
                        "code": "DISTRICT_MISMATCH",
                        "message": "District and verified coordinate disagree.",
                        "field": "/locations/0/location/district",
                    }
                ],
            }
        )
    )
elif mode == "dependency":
    (directory / "status.json").write_text('{"code":"PDF_DEPENDENCY_UNAVAILABLE"}')
else:
    if mode != "missing":
        data = b"%PDF-1.4\ncontrolled unit-test renderer\n%%EOF\n"
        if mode == "truncated":
            data = b"%PDF-1.4\npartial"
        if mode == "oversized":
            data = b"%PDF-1.4\n" + b"x" * 2048 + b"\n%%EOF"
        (directory / "guide.pdf").write_bytes(data)
    (directory / "status.json").write_text('{"ok":true}')
