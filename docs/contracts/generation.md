# Bounded PDF generation

T015 adds [`PdfGenerator`](../../app/services/generation.py), the synchronous
application operation connecting canonical validation, mandatory policy,
publication eligibility, service/district selection, composition, maps, template
and Chromium PDF rendering. It returns PDF `bytes` or a typed
`GuideGenerationError`. T016 supplies shared HTTP errors and T017 exposes the
[PDF download endpoint](pdf-http.md).

T016's [validation endpoint](validation-http.md) now shares the application's
`prepare_guide_request` prerequisites. `GuideInputLimits` adds configurable
whole-snapshot resource/service limits (defaults 200/1,000), also used by direct
generator calls. Map planning/geographical prerequisites now run before worker
launch; the worker still checks maps and actual print readiness independently.

```python
from pathlib import Path

from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.rendering.pdf import PdfGenerationLimits
from app.rendering.template import DEMO_BRANDING
from app.services.generation import PdfGenerator
from scripts.demo_fixtures import load_request

generator = PdfGenerator(
    policy=DEMO_MANDATORY_POLICY,
    branding=DEMO_BRANDING,
    limits=PdfGenerationLimits(browser_cache=Path(".cache/ms-playwright")),
)
pdf_bytes = generator.generate(load_request("personalized"))
# A consumer can send these bytes in a response or explicitly save a review file.
```

The example is fictional. Policy and branding are required, validated server
configuration; neither is inferred or taken from a generation request. A custom
timezone-aware `clock=` can be injected for reproducible generation dates.
There is no source database, source fetch, implicit approval or default dataset.

## Lifecycle and bounds

Share **one generator instance per serving process**. Its thread-safe semaphore
covers validation through rendering and cleanup. The operation is synchronous;
the HTTP integration uses a threadpool route to keep the async event loop available.
Extra requests fail immediately when all slots
are occupied; no waiting queue or hidden background render is created.

| Server setting | Default | Meaning |
| --- | ---: | --- |
| `max_concurrent` | 2 | Maximum active operations per generator instance. |
| `render_timeout_seconds` | 30 | Deadline for the isolated render, including map/template preparation, browser startup, print readiness, PDF production and browser close. |
| `cleanup_timeout_seconds` | 5 | Budget for stopping/reaping the owned process tree; a cleanup failure disables this renderer. |
| `max_document_bytes` | 4,000,000 | Maximum serialized public composition/branding envelope sent to the worker. |
| `max_pdf_bytes` | 20,000,000 | Maximum PDF size accepted from the worker. |
| `temp_root` | OS temporary directory | Existing writable parent for private per-job temporary storage. |
| `browser_cache` | Playwright's environment/default cache | Optional server-owned browser-cache path; `PLAYWRIGHT_BROWSERS_PATH` is inherited when omitted. |

Canonical validation, policy/selection/composition and envelope serialization
precede the rendering deadline. The operation is not a hard deadline for parsing
an arbitrarily large caller object. These rendering bounds do not replace the
HTTP/body/upload limits and deployment controls in T023–T025. Multiple service
instances or server processes multiply the configured concurrency; deployment
must account for that in its resource limits. Windows/container behavior and
capacity targets have not been verified by this macOS task.

Validation and the complete mandatory block are checked before launching a
worker. Only immutable public document facts and server branding cross its stdin
pipe. The worker performs geographical/layout checks, generates controlled HTML,
loads embedded fonts and maps, awaits `window.arrelsPrintReady`, checks basic
document completeness, and creates the complete binary PDF. All attempted
external asset requests are aborted and cause generation failure; no map/font
downloads occur during generation.

Each render uses a new worker and browser. This trades browser reuse for a
straightforward killable lifecycle. A wall-clock supervisor remains effective
when synchronous map code or a pending browser promise hangs. `psutil` tracks
the owned descendants, including Chromium's detached processes. Cleanup freezes
the tree, discovers additional descendants, terminates them, and reaps them
before the private temporary directory is removed. Process identities are
checked rather than blindly signaling reused PIDs. Successful completion,
typed failure, unexpected worker exit and timeout all take the cleanup path.
If supervision cannot confirm cleanup, no PDF is returned and subsequent calls
to that renderer fail until a new generator is configured.
An emergency attempt to terminate/reap the worker itself can use one additional
cleanup budget if process-tree supervision fails. This failure path still
returns an explicit error and disables further rendering on that instance.

No caller dataset or HTML is written to disk. The worker's PDF, status and browser
profiles exist only in a private random job directory and are removed before
success/failure returns. Output is checked for configured size and complete PDF
header/end markers. Optional `pypdf` review checks establish actual valid PDF
structure and required content; it is not a production runtime dependency.
Raw browser output and exception strings are discarded rather than logged or
returned. Error messages come from a safe catalog and existing field diagnostics.

## Typed errors

`GuideGenerationError.kind` is a `GenerationErrorKind` and `.response` uses the
existing `ErrorResponse` contract. The [HTTP adapter](pdf-http.md) maps its kind
to a status without changing the service error.

| Kind | Representative codes |
| --- | --- |
| `invalid_input` | Existing `INVALID_REQUEST`, `MISSING_SOCIAL_SERVICES`; `INVALID_GEOGRAPHY` with location diagnostics. |
| `limit` | `PDF_INPUT_TOO_LARGE`, `PDF_OUTPUT_TOO_LARGE`. |
| `capacity` | `PDF_CAPACITY_EXCEEDED`. |
| `timeout` | `PDF_TIMEOUT`. |
| `dependency` | `PDF_DEPENDENCY_UNAVAILABLE`, `GEOGRAPHY_ASSET_UNAVAILABLE`, `TEMPLATE_ASSET_UNAVAILABLE`, `PDF_STORAGE_UNAVAILABLE`, `PDF_CLEANUP_FAILED`. |
| `rendering` | `DOCUMENT_LAYOUT_FAILED`, `PDF_ASSET_LOAD_BLOCKED`, `PDF_OUTPUT_INVALID`, `PDF_RENDER_FAILED`. |

Map diagnostic paths are translated from composition location indices back to
the original `/dataset/resources/{index}/location/...` request pointers. Unknown
worker results and unexpected exceptions produce safe generic failures, never
an apparently successful partial guide or raw rejected values.

## Installation and verification

Playwright 1.65.2 and psutil 7.2.2 are now runtime dependencies. The runtime/dev
snapshots also include Playwright's resolved greenlet dependency. Browser binaries
are a separate explicit setup step; the application never installs them itself.
For this checkout, reuse the accepted T006 Chromium cache, or install it:

```sh
python -m pip install -r requirements-dev.lock
PLAYWRIGHT_BROWSERS_PATH=.cache/ms-playwright python -m playwright install chromium
python -m pytest -W error
python -m scripts.review_generation --check-failures
```

The review command additionally needs optional `pypdf` from the existing spike
environment. It selects the local cache explicitly, performs real generation,
checks actual PDF structure/required schedules/conditions/mandatory information,
and verifies all observed workers have stopped and job directories are empty.
It saves fictional review PDFs only because this explicit command requests
artifacts, under ignored `outputs/t015-pipeline/`; application generation itself
does not retain them. On macOS the agent sandbox blocks process-tree inspection
and Chromium startup, so both process-supervision tests and browser review may
require execution outside that sandbox. Linux system-library/container setup
remains T025.

Normal tests use controlled subprocess fixtures to verify every authored request
scenario, safe error translation, public-only worker input, real timeout and
detached-child cleanup, input/output caps, semaphore capacity and recovery,
storage/launch/cleanup failures, and fail-closed behavior after cleanup failure.
These fixtures do not pretend to produce real PDFs. The separate review uses
actual Chromium for personalized/full/no-match/mixed-eligibility/long-content
PDFs and three failure modes: invalid geography, a missing browser, and a pending
print promise that times out after Chromium is running. No application test
backdoor is added for that last probe; a test-only worker wrapper injects it.

Print design/physical review remains documented in the
[T014 checklist](print-layout.md). These fictional fixtures and browser checks
make no real-data publication, physical-print or production-readiness claim.

Verification passed with **417 tests**, including 41 focused service/worker
checks, warnings treated as errors, lint/format/dependency/schema checks and
source/wheel builds. Five actual pipeline PDFs total 82 A4 pages (personalized 9,
full 50, no-match 5, mixed-eligibility 9, long-content 9), with required public
details and date/page counters present. Invalid geography, missing-browser and
real-browser timeout probes passed, with every observed process stopped and no
remaining job files. A wheel installed outside the checkout generated a real
nine-page PDF using its packaged worker/map/font/template assets and cleaned
its temporary directory. The current HTTP API also exposes validation and PDF download.
