# PDF download HTTP contract

T017 adds `POST /v1/guides/pdf`, accepting the same canonical
[`GenerateGuideRequest`](schema-v1.md) as the [validation endpoint](validation-http.md).
An empty/omitted filter dimension is unrestricted; full and personalized guides
use one endpoint. The supplied snapshot must contain the complete configured
mandatory Social Services set, including services outside the requested filters.
No Excel upload or normalization step is required.

## Fictional local example

Explicitly select the fictional policy and branding, and use an installed
Chromium cache (see [browser installation](generation.md#installation-and-verification)):

```sh
export ARRELS_MANDATORY_POLICY=demo-v1
export ARRELS_GUIDE_BRANDING=demo-v1
export PLAYWRIGHT_BROWSERS_PATH=.cache/ms-playwright
python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

In another terminal, materialize canonical JSON and download the PDF:

```sh
python -m scripts.demo_fixtures personalized --output outputs/personalized-request.json
curl --fail-with-body --request POST http://127.0.0.1:8000/v1/guides/pdf \
  --header 'Content-Type: application/json' \
  --data-binary @outputs/personalized-request.json \
  --output outputs/personalized.pdf
```

Use scenario `full` for the full supplied snapshot. The fictional demonstration
branding remains visible on every page; it makes no institutional approval claim.
Check the HTTP status and content type before opening a successful PDF:
on failure curl exits nonzero and `--fail-with-body` writes the JSON error body
to the requested output path.

## Success and failure

Success is HTTP 200 with the complete binary PDF and these headers:

```http
Content-Type: application/pdf
Content-Disposition: attachment; filename="arrels-guide.pdf"
Content-Length: <PDF byte count>
Cache-Control: no-store
```

The filename is fixed server text. Request/resource names never enter response
headers. OpenAPI documents the canonical JSON request, binary success and all
JSON error responses. Docs may be disabled without disabling generation.

The route uses one [`PdfGenerator`](generation.md) per application instance in a
threadpool. Its semaphore covers prerequisites, rendering and cleanup. Health
and validation remain available while a render runs; a request beyond configured
PDF capacity receives 503 without waiting for another render slot. Each Uvicorn
worker has its own instance and capacity. Rendering defaults remain two operations,
a 30-second render deadline, a 5-second cleanup budget and a 20 MB output cap.
These are separate from request-byte/resource/service limits.

All prerequisite checks, complete rendering, PDF output checks and worker cleanup
finish before HTTP success is sent. There is no streaming of partial PDF output.
A mandatory-map failure, missing browser, invalid worker output, layout failure
or timeout returns a JSON error without an attachment header. The application
retains neither the supplied dataset nor the PDF after the operation; temporary
rendering files are removed before it returns.

Errors use the shared `ErrorResponse` and `Cache-Control: no-store`:

| Status | Representative failures |
| --- | --- |
| 400 | `MALFORMED_JSON`, `MALFORMED_REQUEST`. |
| 413 | `REQUEST_TOO_LARGE`, `GUIDE_INPUT_TOO_LARGE`, `PDF_INPUT_TOO_LARGE`, `PDF_OUTPUT_TOO_LARGE`. |
| 415 | `UNSUPPORTED_MEDIA_TYPE`: send uncompressed UTF-8 `application/json`. |
| 422 | `INVALID_REQUEST`, `MISSING_SOCIAL_SERVICES`, `INVALID_GEOGRAPHY`, with canonical field pointers. |
| 500 | `PDF_RENDER_FAILED`, `PDF_OUTPUT_INVALID`, `DOCUMENT_LAYOUT_FAILED`, `PDF_ASSET_LOAD_BLOCKED`; unexpected adapter faults use `INTERNAL_ERROR`. |
| 503 | `MANDATORY_POLICY_UNAVAILABLE`, `PDF_BRANDING_UNAVAILABLE`, dependency/storage/cleanup failures, `PDF_CAPACITY_EXCEEDED`, `PDF_TIMEOUT`. |

The [validation contract](validation-http.md#input-formats-and-errors) explains
transport parsing, diagnostic safety and status precedence. Transport decoding
precedes server configuration checks. Missing policy takes precedence over
missing branding; configured generation then applies whole-snapshot limits and
the shared domain/map prerequisites. No raw exception or rejected private value
is returned. A successful validation does not guarantee browser/template/layout
readiness when the PDF is subsequently requested.

## Server configuration

`ARRELS_MANDATORY_POLICY=demo-v1` explicitly selects the fictional mandatory set.
`ARRELS_GUIDE_BRANDING=demo-v1` explicitly selects demonstration branding; unset
leaves PDF generation unavailable while configured validation can still work.
Unsupported branding names fail at startup. Browser installation is explicit;
the application never downloads a browser automatically.

Trusted embedding code can pass validated `mandatory_policy=MandatoryPolicy(...)`,
`guide_branding=GuideBranding(...)` and `pdf_limits=PdfGenerationLimits(...)` to
`create_app(settings, ...)`. Explicit models take precedence over environment
selections. Rendering limits use the pipeline's defaults when omitted; HTTP
resource/service limits are passed to the shared generator from app settings.
Policy, branding, browser paths and limits cannot be supplied in request JSON.
Settings load at app creation and require a restart to change. `/health` checks
liveness; it does not assert that PDF dependencies are ready.

Production confirmation, trusted-caller deployment controls and containerization
remain separate tasks. This route adds no database, automatic publication
approval, or fetching of missing source records.

## Focused review

```sh
python -m pytest tests/test_pdf_api.py tests/test_validation_api.py tests/test_scaffold.py -W error
python -m scripts.review_pdf_http
```

The review command requires installed Chromium and optional `pypdf` from the
existing review environment. It starts temporary loopback Uvicorn servers and
uses an independent standard-library HTTP client to download full/personalized
PDFs. It checks PDF structure, selected resource addresses, selected schedules
and access conditions, generation date, page counters and vector output. It also
checks real missing-browser, missing-mandatory and invalid mandatory-map errors,
stopped rendering processes and empty temporary job storage. It explicitly saves
fictional review PDFs and a report under ignored `outputs/t017-pdf-http/`.
The sandbox may require permission for loopback binding and process/browser use.

Verification: **126 focused tests** passed with warnings treated as errors;
lint/format checks were limited to changed Python files. Live HTTP downloads
produced personalized/full PDFs of 9/50 A4 pages with required selected details.
The three live failure probes returned JSON 422/503 responses. All observed
rendering processes stopped and no temporary job files remained. The full test
suite, builds, dependency checks and unrelated schema checks were intentionally
skipped for this task. Physical print and production confirmation remain separate.
