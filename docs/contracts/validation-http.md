# Guide validation HTTP API

T016 adds `POST /v1/guides/validate` and common JSON error handling. It accepts
the existing [canonical generation request](schema-v1.md), checks generation
prerequisites, and returns selection counts. It does **not** render SVG, HTML
or PDF, read template/font assets, or start a browser. The PDF download endpoint
is available through T017's [download endpoint](pdf-http.md).

## Run the fictional example

Select the demonstration policy explicitly **before starting the server**:

```sh
export ARRELS_MANDATORY_POLICY=demo-v1
python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

In another terminal, with the development environment active:

```sh
python -m scripts.demo_fixtures personalized --output outputs/personalized-request.json
curl --silent --show-error --include \
  -H 'Content-Type: application/json' \
  --data-binary @outputs/personalized-request.json \
  http://127.0.0.1:8000/v1/guides/validate
```

Expected HTTP 200 body:

```json
{
  "valid": true,
  "policyId": "demo-v1",
  "selectedResourceCount": 5,
  "selectedServiceCount": 7,
  "noOrdinaryMatches": false
}
```

The response has a [standalone version-1 schema](../../schemas/v1/validate-guide-response.schema.json).
OpenAPI includes the real canonical request model and every documented error
response; the bounded decoder does not replace it with an undocumented object.
Response counts include retained eligible Social Services. Zero ordinary
matches is still valid and returns the mandatory block's counts with
`noOrdinaryMatches: true`. A complete/full guide means the supplied snapshot,
not a guarantee that the caller supplied every resource in Barcelona.

## Shared prerequisites

Both this endpoint and [`PdfGenerator.generate`](generation.md) call
`prepare_guide_request` in `app/services/prerequisites.py`. It checks:

1. Configured resource/service count limits across the **whole input snapshot**,
   before expanding oversized arrays into schema errors.
2. The strict canonical schema, supported options, identifiers and required facts.
3. The complete server-owned mandatory set, before eligibility projection.
4. Public eligibility and service/district selection.
5. Composition and map planning: selected coordinates, district agreement,
   available licensed geography, map coverage/context and number-callout planning.

Geographical checks apply to selected eligible locations, including mandatory
Social Services outside filters. Excluded records must still be structurally
valid, but their geographical positions do not block the selected guide.
Individual location errors use original canonical request indexes, e.g.
`/dataset/resources/2/location/district`; aggregate context/count issues point
to `/dataset/resources`. Global dependency issues use the empty pointer.

Successful validation is not source publication approval or a guarantee of
real-world accuracy. It does not reserve a render slot or check Chromium,
template/font readiness, renderer-specific input/output limits, print-time
layout, or rendering timeouts. Those can still fail during generation. No
caller snapshot, document or response is persisted; responses use
`Cache-Control: no-store`.

## Configuration

| Setting | Default | Behavior |
| --- | --- | --- |
| `ARRELS_MANDATORY_POLICY` | Unset | Explicit `demo-v1` enables the fictional policy. Unset leaves guide validation unavailable (503); it never infers a demo policy from records. |
| `ARRELS_MAX_REQUEST_BYTES` | 2,000,000 | Maximum received JSON bytes, counting UTF-8 bytes rather than characters. |
| `ARRELS_MAX_RESOURCES` | 200 | Maximum canonical resources in one request. |
| `ARRELS_MAX_SERVICES` | 1,000 | Maximum total canonical services in one request. |

Values load once during application creation; restart after changing settings.
Invalid policy names and nonpositive limits fail at startup. `/health` remains
a liveness check and can return 200 while guide validation lacks a policy or
map dependency. Disabling docs does not disable validation.

A trusted embedding application can instead pass a validated `MandatoryPolicy`
to `create_app(settings, mandatory_policy=policy)`; this takes precedence over
the environment selection. A request cannot supply or override policy, limits,
or publication approval. The server's production confirmation and trusted-caller
deployment controls remain separate tasks; production mode is still unsupported.

Resource/service count limits are also available to application callers through
`PdfGenerator(..., input_limits=GuideInputLimits(...))`. Its default limits match
the API defaults. HTTP generation uses the application's
same configured input limits. Pure map planning now happens before the isolated
render deadline; validation/planning is bounded by these basic input limits,
not by a new end-to-end validation timeout or measured capacity guarantee.

## Input formats and errors

Send a single uncompressed UTF-8 `application/json` document; an explicit UTF-8
charset is accepted. Missing/other media types, other charsets and compressed
bodies receive 415. Empty/truncated JSON, invalid UTF-8, lone surrogate escapes,
duplicate object keys and nonstandard `NaN`/`Infinity` constants receive 400.
With a configured policy, syntactically valid JSON of the wrong shape, including
`null`, receives 422 unless it first exceeds a configured input limit.

The body reader rejects an oversized declared length before reading and checks
actual streamed bytes as well, so omitted or dishonest lengths cannot bypass
the cap. A received length mismatch or disconnected body is a malformed request.
Count limits and strict schema validation follow transport decoding, followed by
domain prerequisites. This is basic guide-input handling; broader upload,
logging, timeout and deployment hardening remains T023.

All application-handled errors use the existing envelope:

```json
{
  "error": {
    "code": "MISSING_SOCIAL_SERVICES",
    "message": "Supply the complete eligible Social Services set required by server policy demo-v1; correct the issues before generation.",
    "issues": []
  }
}
```

Actual missing/invalid mandatory input includes actionable field-level issues;
the empty array above only illustrates the common envelope shape. Rejected
values, private exception text and raw FastAPI/Pydantic error dictionaries are
not returned. This includes ordinary 404/405 errors. Low-level HTTP framing
rejected by the HTTP server or a proxy before reaching the application is
outside this envelope.

| HTTP status | Meaning / representative codes |
| --- | --- |
| 400 | `MALFORMED_JSON`, `MALFORMED_REQUEST`. |
| 413 | `REQUEST_TOO_LARGE`, `GUIDE_INPUT_TOO_LARGE`; count issues identify resource/service limits. Shared rendering-limit errors also map here. |
| 415 | `UNSUPPORTED_MEDIA_TYPE`. |
| 422 | `INVALID_REQUEST`, `MISSING_SOCIAL_SERVICES`, `INVALID_GEOGRAPHY`, with safe field diagnostics. |
| 500 | `INTERNAL_ERROR` for unexpected faults; shared rendering/layout/output failures use their typed generation codes. |
| 503 | Missing server policy or dependency, plus shared render capacity/timeout errors. |

The common adapter maps T015 error kinds consistently for the [PDF route](pdf-http.md):
invalid input → 422, limits → 413, rendering → 500, and capacity/timeout/dependency
→ 503. Validation itself never invokes rendering to exercise those failures.

## Review

```sh
python -m pytest tests/test_validation_api.py -W error
python -m scripts.review_validation
```

The second command starts/stops temporary loopback Uvicorn servers and uses an
independent standard-library HTTP client. It covers all thirteen fixture
scenarios and live 400/413/415/422/503 responses, including an Expect/continue
probe that checks oversized headers before uploading. It writes fictional
request/response examples and a report under ignored `outputs/t016-validation/`.
The agent sandbox may require permission to bind a loopback port. Browser
installation is unnecessary for validation.

Focused tests additionally cover byte-boundary and chunked limits, early
rejection, disconnected bodies, UTF-8 preservation, field-pointer parity with
generation, filtered-out locations, unavailable map context/assets, no implicit
policy fallback, custom server policy, disabled docs, strict settings, consistent
500/503 error translation and resolvable OpenAPI references. Rendering functions,
font loading and subprocess creation are patched to fail during valid fixture
validation, establishing that validation does not use them.

Verification passed with **498 tests**, including 81 focused API/prerequisite
checks, warnings treated as errors, lint/format/dependency/schema checks and
source/wheel builds. The seventeen live HTTP cases passed both from the checkout
and using a wheel installed outside it; the installed API imported no Playwright
or template-rendering module. Required status/body behavior includes live
200/400/413/415/422/503 cases and fault-injected 500/503 adapter checks. Actual
personalized/full PDF regressions still produce complete 9/50-page guides after
the shared-prerequisite refactor. Physical print and production confirmation
remain separate from these HTTP checks.
