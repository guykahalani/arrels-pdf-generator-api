# Arrels Street Guide API

Standalone service for generating printable street guides from approved resource snapshots. The accepted **T003 scaffold** provides health and API documentation. The accepted **T004** adds canonical/candidate schemas; see the [schema 1.0 contract](docs/contracts/schema-v1.md). The accepted T015 adds an application-level PDF pipeline. The accepted T016 exposes the validation HTTP endpoint. The accepted T017 adds [PDF downloads](docs/contracts/pdf-http.md). Excel normalization, production controls, and Docker packaging remain later tasks in [TASKS.md](TASKS.md).

## Local setup

Use **Python 3.14**. The scaffold was verified on macOS arm64; compatibility with other Python versions and the eventual PDF/GIS stack has not been established. Check your interpreter: the system `python3` may be an older version. No database, map API, or rendering system libraries are needed for this scaffold.

From the repository root:

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.lock
python -m pip install --no-build-isolation --no-deps -e .
cp .env.example .env
python -m uvicorn app.main:create_app --factory --reload --host 127.0.0.1 --port 8000
```

On this workspace's Mac, `python3.14` is available at `/opt/homebrew/bin/python3.14`. Stop the server with Ctrl+C. The editable install makes local source changes available without reinstalling.

Open [interactive documentation](http://127.0.0.1:8000/docs), or check the endpoints:

```sh
curl --fail http://127.0.0.1:8000/health
curl --fail http://127.0.0.1:8000/openapi.json
```

`/health` returns `{"status":"ok"}`. It checks process liveness, not PDF/map readiness or data approval. Swagger UI at `/docs` uses FastAPI's default externally hosted browser assets; viewing that UI needs internet access. The JSON schema at `/openapi.json` and health endpoint can be used locally without those assets.

## Configuration

Settings load from `.env` in the working directory, with process environment variables taking precedence. The example file contains no secrets. Do not commit local `.env` files.

| Variable | Default | Meaning |
| --- | --- | --- |
| `ARRELS_ENVIRONMENT` | `development` | Accepts `development` or `test`. Production mode is deliberately unsupported until its required configuration and access controls exist. |
| `ARRELS_DOCS_ENABLED` | `true` | Enables `/docs` and `/openapi.json`; setting it to `false` disables both. |
| `ARRELS_MANDATORY_POLICY` | Unset | Explicit `demo-v1` selects the fictional mandatory set. Guide validation returns 503 until a server policy is configured. |
| `ARRELS_GUIDE_BRANDING` | Unset | Explicit `demo-v1` selects demonstration branding. PDF generation requires both policy and branding; unset branding returns 503. |
| `ARRELS_MAX_REQUEST_BYTES` | `2000000` | Maximum received JSON bytes for guide HTTP requests. |
| `ARRELS_MAX_RESOURCES` | `200` | Maximum canonical input resources. |
| `ARRELS_MAX_SERVICES` | `1000` | Maximum canonical input services across resources. |

The host and port are Uvicorn command-line options. Unknown environment modes and invalid boolean settings fail during application creation. There is no database configuration or source dataset loading at startup.

To try fictional HTTP validation, set `ARRELS_MANDATORY_POLICY=demo-v1` before
starting/restarting the server. See the [validation API guide](docs/contracts/validation-http.md)
for a complete curl example, success counts and error semantics. This endpoint
needs no Chromium installation and does not approve the supplied resource facts.

For fictional PDF downloads, also set `ARRELS_GUIDE_BRANDING=demo-v1`, install
Chromium and set `PLAYWRIGHT_BROWSERS_PATH` to its cache when using a custom path.
See the [PDF HTTP guide](docs/contracts/pdf-http.md) for setup and curl examples.
The endpoint returns the complete `application/pdf` attachment `arrels-guide.pdf`
or a JSON error after generation/cleanup finishes.

Private source files belong in ignored `resources/` or `private-data/`; local generated documents belong in ignored `outputs/`, and temporary artifacts in ignored `tmp/`. Ignore rules are a convenience: review staged files before committing. Reviewed fictional fixtures and example PDFs will be added explicitly in later tasks.

## Checks and dependency updates

```sh
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m pip check
python -m scripts.export_schemas --check
python -m build --no-isolation
```

The smoke suite checks health, documentation/schema availability, environment precedence, disabling docs, and invalid configuration. It uses in-process HTTP requests and does not need a listening server or database. The test dependency follows [Starlette's supported HTTP client](https://starlette.dev/testclient/).

Contract checks also cover required fields, strict types, unknown access values, preserved source text, scoped ID uniqueness, taxonomy membership, incomplete candidates, and diagnostics without rejected values. Schema artifact checks detect drift between the models and tracked JSON.

Direct runtime and development dependencies are pinned in `pyproject.toml`. `requirements.lock` captures the resolved runtime dependency tree; `requirements-dev.lock` includes that tree plus test/lint/build tools. They are pip-compatible version snapshots, not hash-verified lockfiles, resolved on Python 3.14/macOS arm64. Install the lockfiles for repeatable dependency versions. Installing `.[dev]` alone can resolve different transitive versions.

To update dependencies, resolve the reviewed pins in a fresh environment, freeze runtime dependencies into `requirements.lock` before installing development tools, then freeze the combined environment into `requirements-dev.lock`. Exclude the editable project entry from snapshots. Re-run the checks above and review both lockfiles. The exact build backend is pinned in `pyproject.toml` and included in the development snapshot.

## Code boundaries and references

| Path | Responsibility |
| --- | --- |
| `app/main.py`, `app/core/` | Application factory and local settings |
| `app/api/` | HTTP endpoints and transport models |
| `app/adapters/` | Legacy/source-specific normalization |
| `app/models/` | Versioned canonical/candidate schemas, taxonomy, and diagnostics |
| `app/domain/` | Pure eligibility, filtering, and composition logic |
| `app/rendering/` | Maps, guide templates and isolated PDF rendering |
| `app/services/` | Shared guide prerequisites and bounded PDF generation |
| `tests/` | Service and domain checks |

See the [PRD](PRD.md), [accepted architecture decisions](docs/decisions/001-mvp-architecture-and-contract.md), and [legacy source audit](docs/data/legacy-source-audit.md). The framework setup follows [FastAPI's application documentation](https://fastapi.tiangolo.com/tutorial/first-steps/) and [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/).

T005's accepted [fictional demonstration fixtures](examples/fixtures/demo-v1/README.md) provide a 40-location/78-service dataset, targeted selection expectations, and invalid inputs. Inspect them with `python -m scripts.demo_fixtures --list` and check their schema outcomes with `python -m scripts.demo_fixtures --check`. These invented records are for development only.

T006's accepted [map/PDF experiment](experiments/map_pdf/README.md) includes printable samples, an offline OSM vector snapshot, licensed fonts, and measured results. It uses the optional `requirements-spike.lock` environment; ordinary API development does not require Chromium or WeasyPrint. The [accepted decision](docs/decisions/002-map-pdf-feasibility.md) selects Chromium and records the remaining production work.

T007's accepted [offline geography bundle](docs/geography/README.md) packages official district geometry, unmarked map context, source/license notices, district lookup and coverage diagnostics. Its geometry/projection dependencies are included in the ordinary runtime. Inspect the bundle and fixtures with `python -m scripts.check_geography`; no map API or database is contacted.

T008's accepted [public eligibility module](docs/contracts/eligibility.md) retains active, published resources and services with explicit direct access, and copies approved fields into a separate immutable public model. Run mandatory-set validation before this projection.

T009's accepted [mandatory Social Services validator](docs/contracts/mandatory-services.md) checks every server-configured pair before selection and reports absent or invalid mandatory records through safe field diagnostics. The fictional `demo-v1` policy must be selected explicitly; API integration remains a subsequent task.

T010's accepted [service/district selection](docs/contracts/filtering.md) combines mandatory validation, public eligibility, and service-level filtering, retaining eligible Social Services and signaling zero ordinary matches for later document composition.

T011's accepted [document composition model](docs/contracts/composition.md) provides ordered thematic entries and map locations with shared numbers, Spanish selection summaries/no-match text, preserved public details, and an injectable Madrid generation date. Map/template rendering remains subsequent work.

T012's accepted [printable map renderer](docs/geography/rendering.md)
consumes that composition model and produces offline SVG overviews/detail maps
with unchanged guide numbers, true-position callouts, navigation context and
attribution. Generate fictional review artifacts with `python -m scripts.review_maps`;
the optional `--pdf` flag uses T006's browser tools for map-only A4 review sheets.
The current integrated guide and PDF endpoint use these maps.

T013's accepted [A4 document template](docs/contracts/template.md)
renders the composition model with Spanish labels, preserved source details,
explicit demonstration branding and bundled fonts. Generate fictional HTML
reviews with `python -m scripts.review_template`; `--pdf` adds optional browser
review PDFs. The template visibly marks its empty map slot; map integration and
complete-guide pagination remain T014.

T014's accepted [integrated guide layout](docs/contracts/print-layout.md)
combines the directory and map atlas with detail-map links, repeated
resource headings for long entries, and dynamic page numbering. Generate
fictional review guides with `python -m scripts.review_guide --pdf` using the
optional T006 browser environment. T015 supplies bounded PDF orchestration;
T017 exposes the HTTP download endpoint.

T015's accepted [bounded PDF generation operation](docs/contracts/generation.md)
accepts canonical requests and returns PDF bytes with explicit
server policy/branding, concurrency limits, a killable rendering deadline and
temporary-file cleanup. Run `python -m scripts.review_generation --check-failures`
in the existing browser/review environment for fictional pipeline samples. This
is a synchronous application service used by the T017 download route in a threadpool.
The documentation explains the separate browser installation and
process-supervision requirements.

T016's accepted [validation API](docs/contracts/validation-http.md)
exposes `POST /v1/guides/validate` with shared domain/map prerequisites, bounded
JSON input and consistent HTTP error envelopes. Run `python -m scripts.review_validation`
for real loopback HTTP checks and fictional request/response examples.

T017's accepted [PDF HTTP endpoint](docs/contracts/pdf-http.md) exposes
`POST /v1/guides/pdf` with the same canonical request and server input limits.
Run `python -m scripts.review_pdf_http` in the browser/review environment for
independent HTTP downloads of full/personalized PDFs and real failure probes.
Fictional review artifacts are saved explicitly under `outputs/t017-pdf-http/`.
