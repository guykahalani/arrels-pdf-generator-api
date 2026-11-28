# Arrels implementation tasks

Based on [PRD.md](PRD.md). This is the implementation backlog. The workspace contains the PRD, four reference files in `resources/`, a Git repository, and the accepted T003 application scaffold.

## Workflow

- Pick up a task only when you explicitly ask for its ID. Each task is intended to produce one reviewable change; the commit message is a suggestion for your eventual commit.
- After implementation and relevant checks, leave the task awaiting your validation. Mark it `done` only after you confirm acceptance. Do not automatically start the next task, commit, or push. When explicitly requested, use commit messages in the form `TASK ID: TASK MESSAGE`.
- Status values are `done`, `ready to be picked up`, and `blocked by [task ID]`. Multiple blocking IDs mean all listed tasks must be done. Because there is no separate review status, an implemented task remains `ready to be picked up` with an added review note until you validate it.
- After you validate a task, update its status and make dependent tasks ready when all their dependencies are done. Ready does not mean authorized to start.
- IDs are stable. Tasks are ordered roughly by implementation sequence; independent tasks can become ready together. Checks below are the acceptance criteria for your review.
- P0 is the MVP. Production confirmation tasks are separate gates for operational use, so a clearly labeled fictional demonstration can be completed without claiming real data approval. P1/P2 work requires an explicit task pickup too.

## P0 — contract, foundations, and early feasibility

### T001 — Record implementation decisions and unresolved assumptions

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Decision record: [docs/decisions/001-mvp-architecture-and-contract.md](docs/decisions/001-mvp-architecture-and-contract.md).
- **Description:** Turn the proposed stack and contract into a short decision record. Establish the MVP boundaries, category/type and district identifiers, Spanish template labels, Catalan content preservation, mandatory Social Services policy configuration, and the distinction between demonstration and production settings. Record unresolved Arrels decisions and their owners rather than inventing answers.
- **Commit message:** `docs: record MVP architecture and integration decisions`
- **Checks:** Decisions cover PRD §§5–9, 11–12 and 16; complete and pre-filtered caller snapshots are supported; production approval questions remain explicit. The complete mandatory set is never inferred from the presence of a single record.

### T002 — Audit reference files and document the Excel mapping

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Audit: [docs/data/legacy-source-audit.md](docs/data/legacy-source-audit.md); all 172 columns: [docs/data/legacy-excel-columns.md](docs/data/legacy-excel-columns.md). Taxonomy refinements and Social Services confirmations remain explicit follow-ups.
- **Description:** Inspect the workbook, saved questionnaire, annual guide, and challenge PDF in `resources/`. Document sheet/header positions, duplicate and appended columns, category/type mappings, service-specific access fields, additional healthcare locations, coordinate sources, and private fields. Inventory reusable guidance and branding needs from the guide.
- **Commit message:** `docs: map legacy source fields and import coverage`
- **Checks:** Mapping uses explicit column identities where headers repeat, identifies unsupported/ambiguous fields, and distinguishes observations from confirmed public information. Documentation contains no copied internal contacts or raw sensitive rows.

### T003 — Scaffold the standalone service and development tooling

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Scaffold includes `/health`, `/docs`, settings, pinned dependencies, and [local setup instructions](README.md). Verified on Python 3.14: five smoke checks (warnings treated as errors), lint/format checks, dependency consistency, source/wheel builds, and live health/docs/OpenAPI responses from a clean wheel installation outside the source checkout. No later task has been started.
- **Description:** Create the agreed API project structure, dependency configuration, test setup, environment configuration, and basic run instructions. Implement `/health` and `/docs`; keep adapters, domain rules, and rendering in separate modules. Add ignore rules for environments, temporary files, and private input/output artifacts.
- **Commit message:** `chore: scaffold standalone guide API`
- **Checks:** A clean local setup can start the service, load OpenAPI documentation, and pass a health smoke check. The service requires no database. Git initialization, committing, and pushing remain manual.

### T004 — Implement the versioned JSON contract and diagnostics

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Includes contract models, incomplete candidates, safe field diagnostics, versioned JSON Schemas/registry, and fictional contract examples. Verified: 59 tests with warnings treated as errors, lint/format checks, dependency consistency, generated-schema consistency, documentation links, and source/wheel builds. See [schema 1.0 contract](docs/contracts/schema-v1.md) for T002-based taxonomy additions and the distinction between structural validity and later eligibility/mandatory checks. No new HTTP endpoints or later tasks have been implemented.
- **Description:** Implement dataset, resource, service, filter, options, and error schemas. Define a separate candidate/diagnostic contract that can represent incomplete Excel normalization results without presenting them as valid generation input. Define ID uniqueness rules and validate coordinates, dates, categories, districts, supported languages/options, and required fields.
- **Commit message:** `feat: define canonical guide schemas and validation errors`
- **Checks:** Unknown access values remain `null`; malformed data receives field-level diagnostics; missing/invalid location or schedule data cannot silently become render-ready. Contract examples and critical validation tests cover valid and invalid payloads.

### T005 — Add fictional datasets and expected selection results

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Includes a fictional 40-location/78-service dataset, mixed-eligibility input, six failure inputs, demo-policy references, thirteen explicit scenario expectations, and request materialization. Verified: 65 tests with warnings treated as errors, all thirteen structural outcomes, lint/format and schema consistency checks, a materialized personalized request, fixture capacity, and documentation links. See [fixture guide](examples/fixtures/demo-v1/README.md). Domain outcomes are stored expectations for future modules; no eligibility, policy enforcement, filtering, rendering, or HTTP work from later tasks has been implemented.
- **Description:** Create clearly labeled fictional fixtures for a full guide, a personalized guide, and failure cases. Include all configured demonstration Social Services, multiple services per location, different districts, restricted records, unknown access, long content, and a dataset of at least 40 resources and 76 services.
- **Commit message:** `test: add fictional guide datasets and expected selections`
- **Checks:** Fixtures contain no real private information and make no production approval claim. Expected results cover showers/storage in Ciutat Vella and Sant Martí, Social Services outside those districts, and zero ordinary matches.

### T006 — Prove geographical map and PDF rendering feasibility

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Includes the offline OSM/SVG → Chromium experiment, licensed map/font assets, three sample PDFs, and measured evidence. Verified: 70 tests, lint/format/dependency/schema checks, independent projection and marker coverage, embedded fonts/Unicode text, complete selected service text, vector map output, grayscale PDF preview, and zero rendering network requests. Personalized samples are 3 A4 pages; full 40-location/78-service sample is 14 pages; generation measured about 0.6 s per sample with a reused browser. See [decision record](docs/decisions/002-map-pdf-feasibility.md) and [reproduction guide](experiments/map_pdf/README.md). WeasyPrint's native-library probe failed; Chromium passed the actual PDF checks. Production geography, templates, and API integration remain later tasks.
- **Description:** Build a small reproducible experiment using the fictional data to choose the PDF renderer and licensed Barcelona map approach. Verify selectable text, embedded fonts, geographic alignment, printable map resolution, and required native dependencies. Record the decision and asset/license sources.
- **Commit message:** `chore: verify map and PDF rendering feasibility`
- **Checks:** A sample A4 PDF contains a real geographical map and aligned numbered markers. Document initial render timing, monochrome quality, map coverage, licensing feasibility, and any unresolved dependency; a schematic map does not count as success.

## P0 — domain rules and document generation

### T007 — Prepare licensed Barcelona geography and district lookup

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Includes ten official districts/twelve controls, 47,734 unmarked OSM features, strict coordinate/projection/coverage helpers, boundary/mapping diagnostics, and offline preparation/audit tools. Verified: 88 tests, lint/format/dependency/schema checks, all forty fictional district assignments, byte-for-byte asset rebuild, and offline lookup from a clean installed wheel outside the source checkout without browser/preparation tools. See [geography guide](docs/geography/README.md) and [reference map](docs/geography/reference-map.png). No resource facts or fixture selections were changed; rendering/API integration remain later tasks.
- **Description:** Package or reproducibly prepare the selected unmarked basemap, district boundaries, useful roads, and landmarks. Implement coordinate projection, coverage checks, and district resolution from verified coordinates or an approved mapping. Include attribution and provenance.
- **Commit message:** `feat: add Barcelona basemap and district resolution`
- **Checks:** Known geographic control points align with the map; district and boundary edge cases have explicit behavior. Core generation has no paid API requirement, map assets permit printed output, and unsupported locations produce diagnostics.

### T008 — Enforce resource and service publication eligibility

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Includes pure resource/service eligibility, immutable public-field projections, and 117 focused tests covering all 108 status/access combinations, mixed/full fixtures, preservation of public details, and exclusion of nested private source fields. Verified: all 205 tests with warnings treated as errors, lint/format checks, schema-artifact consistency, and diff whitespace checks. See [eligibility guide](docs/contracts/eligibility.md). Mandatory policy, request filtering, and API/rendering integration remain subsequent tasks.
- **Description:** Implement pure eligibility rules requiring both resources and services to be active and published, with service direct access explicitly `true`. Use public-field allowlists and exclude private source metadata from the document-facing model.
- **Commit message:** `feat: enforce public guide eligibility rules`
- **Checks:** Tests cover every resource/service status combination, `null` and false access, mixed-eligibility services within a resource, and private-field exclusion. Eligibility never grants approval to raw submissions.

### T009 — Validate the complete mandatory Social Services block

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Includes immutable server policy configuration, an explicitly selected fictional demo policy, complete exact-pair validation before projection/selection, and safe missing/invalid record diagnostics. Verified: all 241 tests with warnings treated as errors (36 focused mandatory-policy tests), lint/format checks, schema-artifact consistency, and diff whitespace checks. See [mandatory validation guide](docs/contracts/mandatory-services.md). Request filtering, HTTP integration, and production policy confirmation remain subsequent tasks.
- **Description:** Implement the explicit mandatory-set policy agreed in T001, using fictional identifiers for the demonstration. Check completeness, eligibility, and required public details before generation, including for pre-filtered caller snapshots. Return actionable missing/invalid-record diagnostics.
- **Commit message:** `feat: enforce complete mandatory Social Services input`
- **Checks:** Tests reject missing, incomplete, inactive, unpublished, or referral-only mandatory services. A single Social Services record does not satisfy a larger configured set. The renderer never fetches absent records or treats demonstration policy as Arrels confirmation.

### T010 — Implement service and district filtering

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Includes pure service-level filtering, a combined mandatory-validation/eligibility/selection entry point with explicit server policy, immutable public selections, and an ordinary-service no-match signal for T011. Verified: all 285 tests with warnings treated as errors (44 focused filtering checks), lint/format checks, schema-artifact consistency, and diff whitespace checks. The unchanged `long-content` input contains three additional matching legal-advice services; corrected its stored expectation and documented the evidence. See [filtering guide](docs/contracts/filtering.md). Composition, map numbering, notice text, and HTTP/rendering integration remain subsequent tasks.
- **Description:** Select services using OR across category/type alternatives, OR across districts, and AND between service and district criteria. Treat empty/omitted dimensions as unrestricted, retain eligible Social Services regardless of filters, and remove unrelated services from included resources.
- **Commit message:** `feat: filter guide services and preserve Social Services`
- **Checks:** Pure domain tests cover the PRD example, full guides, empty filters, bundled services, and zero ordinary matches. Mandatory services never bypass eligibility checks.

### T011 — Build the source-independent document composition model

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Includes immutable document models, deterministic sections/entries/map numbers, resource-ID location identity, complete selected public details, Spanish selection summaries/no-match notice, and a once-read injectable Europe/Madrid generation clock. Verified: all 316 tests with warnings treated as errors (31 focused composition tests), lint/format checks, schema-artifact consistency, and diff whitespace checks. Fictional review JSON samples generated locally in ignored `outputs/t011-personalized.json` and `outputs/t011-no-matches.json`. See [composition guide](docs/contracts/composition.md). Map/template rendering and pipeline/API integration remain subsequent tasks.
- **Description:** Convert selected services into ordered sections, entries, map locations, selection summaries, and the no-matches notice. Assign deterministic map numbers shared by services at the same physical location. Carry approved wording, schedules, access conditions, public contacts, appointment/women/pet notes, and generation date into the model.
- **Commit message:** `feat: compose guide sections and shared map identifiers`
- **Checks:** Multiple services and categories at one location use the same number; separate physical locations remain distinct. Ordering and dates are reproducible under an injected clock, approved text is preserved, and empty sections are omitted.

### T012 — Render complete, legible geographical maps

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Adds offline vector SVG overviews/detail maps from T011, an explicit resource/number/panel index, bounded true-position callouts, dense/coincident marker handling, district/road/landmark context, scale/north/legend, and packaged attribution. Verified: all 347 tests with warnings treated as errors (31 focused map checks), lint/format/dependency/schema checks, source/wheel builds, and offline map generation directly from the built wheel outside the checkout without optional rendering imports. Eight fictional color/monochrome map-only PDFs (48 A4 sheets) pass page-count, text-clipping, selectable-number, embedded-font and vector-output checks with zero browser network requests. Monochrome overview/personalized/crowded maps and rasterized PDF pages were inspected. See [map rendering guide](docs/geography/rendering.md) and fictional review artifacts in ignored `outputs/t012-maps/`. Physical print review, guide template, integrated pagination, PDF pipeline and HTTP endpoints remain subsequent tasks.
- **Description:** Render dynamic numbered locations with usable bounds, navigation context, legend, and attribution. Handle adjacent/overlapping markers and distant mandatory locations with an overview, inset, or additional map where necessary. Validate every included location against supported geography.
- **Commit message:** `feat: render printable maps for all selected locations`
- **Checks:** Every document map ID is locatable without misleading displacement. Nearby and distant fixtures remain readable in monochrome; invalid coordinates, unavailable map assets, or uncovered locations fail explicitly instead of dropping markers.

### T013 — Implement the default A4 document template

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Adds the packaged Jinja2 A4 template, explicit configurable demonstration branding, licensed local Noto Sans fonts, Spanish labels with untouched source facts, all public practical details, and a visibly unfinished map slot. Verified: all 361 tests with warnings treated as errors (14 focused template checks), lint/format/dependency/schema checks, source/wheel builds, offline rendering from the built wheel outside the checkout without optional tools, copied font/license consistency, and documentation links. Eight fictional template-only PDFs (80 A4 pages) preserve all source details and embedded fonts, have no horizontal overflow or browser network requests, and carry a fictional-data notice on every page. Personalized/mandatory-only/full/long-content cases pass in color and monochrome; the personalized monochrome preview was visually inspected. See [template guide](docs/contracts/template.md) and fictional review artifacts in ignored `outputs/t013-template/`. Map integration, page numbering and robust complete-guide pagination remain T014; no HTTP endpoint or production PDF pipeline was added.
- **Description:** Build the HTML/CSS template using the composition model: header, generation date, selection/full-guide summary, map slot, thematic entries, mandatory Social Services, slogan, and footer. Use configurable branding with clearly labeled demonstration assets until official assets are confirmed.
- **Commit message:** `feat: add accessible A4 guide template`
- **Checks:** Spanish labels preserve approved source content without automatic translation. Entries include practical details; no recipient information appears. Typography targets 11–12 pt, margins are at least 12 mm, and colors/icons do not carry meaning alone.

### T014 — Integrate maps and verify pagination and print quality

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Integrates T012 maps at 180 mm width with the T013 directory, local detail-map links, repeated resource headers, measured print preparation, dynamic page counters and explicit composition/layout failures. Verified: all 376 tests with warnings treated as errors (15 focused integration checks), lint/format/dependency/schema checks, source/wheel builds, offline integrated rendering from the built wheel outside the checkout without optional tools, and documentation links. Twelve fictional PDFs (272 A4 pages) cover personalized/distant mandatory, full, no-match, long-paragraph, crowded/coincident and unbroken-text cases in both color modes. Checks confirm complete source text, short-entry grouping, sequential counters, map markers/panels/credits, embedded fonts, vector maps, no horizontal overflow or browser network requests, and no orphaned section/resource headings or empty pages. Oversized map/header probes reject before export; monochrome PDF pages were visually inspected. See [print-layout guide and physical review checklist](docs/contracts/print-layout.md) and fictional outputs in ignored `outputs/t014-guide/`. Physical printer output has not been verified; the manual checklist remains available. Browser lifecycle/timeouts/concurrency and HTTP integration remain T015–T017.
- **Description:** Place maps in the template and implement dynamic page numbering, sensible section breaks, and resource grouping. Handle long entries and large guides without clipping, truncating access conditions, orphaning headings, or excessive font shrinking.
- **Commit message:** `feat: integrate guide maps and robust print pagination`
- **Checks:** Review small personalized, full-size, long-text, overlapping-marker, and distant-location PDFs. Text is selectable, fonts are embedded, pages remain legible in grayscale, and all entry/map numbers agree. Record a manual print review checklist.

### T015 — Implement the bounded PDF generation pipeline

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Adds the synchronous canonical-request-to-PDF application service with explicit policy/branding, bounded thread-safe concurrency, an isolated worker/browser deadline, private temporary storage, process-tree cleanup and safe typed failures. Verified: all 417 tests with warnings treated as errors (41 focused service/worker checks), lint/format/dependency/schema checks, source/wheel builds, documentation links, and actual PDF generation from a wheel installed outside the checkout. Five actual pipeline PDFs (82 A4 pages) cover full/personalized/no-match/mixed/long-content input with required public details; geography/dependency and running-Chromium timeout probes return explicit failures, stop observed descendants and leave no job files. Subprocess tests cover all thirteen authored scenarios, detached-child timeout cleanup, input/output caps, concurrent capacity/recovery, private-error suppression and disabled rendering after cleanup failure. See [generation guide](docs/contracts/generation.md) and fictional actual-pipeline review artifacts in ignored `outputs/t015-pipeline/`. HTTP integration remains T016–T017; no source datasets or generated PDFs are retained by the application operation by default.
- **Description:** Connect validation, eligibility, filtering, composition, maps, and PDF rendering into one service operation. Bound rendering time and concurrency, clean temporary artifacts on success/failure, and translate renderer/map failures into typed application errors.
- **Commit message:** `feat: implement bounded PDF generation pipeline`
- **Checks:** Valid input produces a complete binary PDF; critical prerequisites fail before a misleading partial guide is returned. Timeout and dependency-failure checks verify cleanup and explicit errors. Datasets and PDFs are not persisted by default.

## P0 — HTTP integration and legacy normalization

### T016 — Expose request validation and consistent HTTP errors

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Adds the validation HTTP route, shared schema/policy/selection/map-planning prerequisites, explicit server policy selection, basic byte/resource/service limits, safe error envelopes, a versioned validation response and complete OpenAPI request/error metadata. Verified: all 498 tests with warnings treated as errors (81 focused API/prerequisite checks), lint/format/dependency/schema checks, source/wheel builds and documentation links. Seventeen live loopback HTTP cases cover all thirteen fixtures plus malformed/unsupported/oversized/unconfigured requests; the same review passed from an installed wheel outside the checkout without importing browser/template rendering. Typed 500/503 mappings, canonical field paths, streamed limits, early count rejection, policy configuration and no-render behavior pass focused checks. Real personalized/full PDF regressions still produce complete 9/50-page guides. See [validation HTTP guide](docs/contracts/validation-http.md) and fictional live-HTTP artifacts in ignored `outputs/t016-validation/`. PDF download remains T017.
- **Description:** Implement `POST /v1/guides/validate` using the generation request and domain prerequisites, without rendering. Standardize error bodies and status mappings for malformed requests, oversized inputs, unsupported media, invalid data, rendering failures, and unavailable dependencies.
- **Commit message:** `feat: expose guide validation and consistent API errors`
- **Checks:** Endpoint tests verify actionable codes and field paths, including `MISSING_SOCIAL_SERVICES`, and the documented 400/413/415/422/500/503 semantics where applicable. Validation and generation use the same domain prerequisites; runtime rendering can still fail separately.

### T017 — Expose the PDF download endpoint

- **Status:** done
- **Review note:** Accepted through your instruction to commit and push on 2026-11-28. Adds `POST /v1/guides/pdf` using one bounded generator per app instance in a threadpool, shared canonical JSON/input limits, explicit server policy/branding, the documented PDF attachment headers, no-store responses and binary/error OpenAPI metadata. Verified: 126 focused PDF API/validation/scaffold checks with warnings treated as errors, lint/format checks on changed Python files and diff whitespace checks. An independent standard-library HTTP client downloaded personalized/full PDFs (9/50 A4 pages) with required selected details, date/page counters and vector output; missing mandatory input, invalid mandatory-map geography and a missing browser returned JSON 422/503 errors without attachments. All observed rendering processes stopped and temporary job directories were empty. See [PDF HTTP guide](docs/contracts/pdf-http.md) and fictional review artifacts in ignored `outputs/t017-pdf-http/`. Per your instruction, full suites, builds, dependency checks and unrelated schema checks were skipped.
- **Description:** Implement `POST /v1/guides/pdf` for canonical JSON requests. Return PDF bytes with the documented content type and attachment filename; expose full and personalized generation through the same contract.
- **Commit message:** `feat: expose canonical JSON to PDF endpoint`
- **Checks:** An independent HTTP client downloads a full and personalized PDF without Excel. Endpoint checks cover headers, valid output, invalid input, dependency failure, and absence of silently incomplete success responses.

### T018 — Implement safe workbook ingestion and candidate diagnostics

- **Status:** ready to be picked up
- **Description:** Implement `.xlsx` reading for the mapped worksheet and columns. Enforce file, archive expansion, row, column, and processing limits; reject malformed workbooks and unsupported formats. Preserve row/column provenance in restricted diagnostics and parse submission IDs as strings with precision-loss warnings where applicable.
- **Commit message:** `feat: ingest legacy workbooks with bounded candidate parsing`
- **Checks:** Synthetic workbook tests cover repeated headers, missing sheets, malformed/oversized archives, formulas without usable values, and large numeric identifiers. Candidate parsing never sets publication approval automatically.

### T019 — Normalize resource identities, physical locations, and districts

- **Status:** blocked by [T007], [T018]
- **Description:** Resolve original/alternative names, addresses, coordinate fields, and separate service locations, including healthcare. Use verified coordinates or approved mapping for districts, detect questionable Maps viewport coordinates, and surface uncertain identity/location matches for external review.
- **Commit message:** `feat: normalize legacy resource locations and districts`
- **Checks:** Tests cover additional locations, invalid/missing coordinates, ambiguous addresses, and unresolved districts. Historical records are not merged merely because an organization name matches; district or coordinate values are never guessed.

### T020 — Normalize legacy services and preserve access details

- **Status:** blocked by [T018], [T019]
- **Description:** Unflatten supported service groups into canonical candidates using T002's mapping. Distinguish categories from types; split independently described services where supported, preserving schedules, exceptions, appointment instructions, women-specific details, pets, and free-text access conditions.
- **Commit message:** `feat: normalize legacy service groups and access information`
- **Checks:** Representative synthetic rows cover all mapped categories, direct/referral/unknown access, differing service conditions, and unsupported fields. Original wording survives normalization; unknown values remain unknown rather than false.

### T021 — Detect historical conflicts and enforce import privacy

- **Status:** blocked by [T020]
- **Description:** Report duplicate submissions, conflicting availability/access answers, incomplete candidates, unmapped meaningful fields, and potentially imprecise identifiers. Apply explicit public-field mapping; keep internal contacts, caller details, edit links, and submission metadata out of public candidates/rendering data unless explicitly approved.
- **Commit message:** `feat: diagnose legacy conflicts and protect private fields`
- **Checks:** Tests prove the newest submission is not auto-approved and contradictions are not silently resolved. The supplied workbook can be inspected/imported locally with documented coverage; sensitive source rows are not committed to fixtures or exposed in public errors.

### T022 — Expose Excel normalization separately from generation

- **Status:** blocked by [T016], [T021]
- **Description:** Implement `POST /v1/normalize/excel` with multipart field `file`, returning candidate data plus field-level issues. Document how external review/approval produces render-ready canonical input and which legacy fields/categories remain unsupported.
- **Commit message:** `feat: expose Excel normalization with candidate diagnostics`
- **Checks:** Multipart and error cases match the HTTP contract. Unresolved candidates cannot silently pass as approved generation input, and the endpoint does not publish or persist imported data.

## P0 — operational checks and MVP handoff

### T023 — Harden input handling and the trusted publication boundary

- **Status:** blocked by [T017], [T022]
- **Description:** Apply request/upload limits, template escaping, restricted asset loading, rendering timeouts, and privacy-conscious logging across endpoints. Establish deployment configuration that restricts normalization and accepts publication claims only from trusted callers; document the chosen access mechanism without adding account management.
- **Commit message:** `fix: harden generation inputs and publication trust boundary`
- **Checks:** Focused checks cover HTML injection, arbitrary URL/local-file fetch attempts, oversized inputs, timeout cleanup, and private data in logs/errors. Core rendering only loads controlled assets; upstream publication approval remains external.

### T024 — Add end-to-end acceptance regressions

- **Status:** blocked by [T023]
- **Description:** Exercise the public API with full, personalized, empty-match, long-content, and invalid fixtures. Verify the critical contract from input selection through public PDF text and map identifiers, plus Excel diagnostics. Reuse existing module tests rather than duplicate implementation details.
- **Commit message:** `test: cover end-to-end guide acceptance scenarios`
- **Checks:** Regression checks cover PRD §14, including referral/private exclusions, complete Social Services, date, pagination, mandatory-map failure, and field-level errors. Visual/physical print review items are identified separately from assertions automation can substantiate.

### T025 — Package a reproducible single-container deployment

- **Status:** blocked by [T023]
- **Description:** Add the Docker image and configuration containing renderer dependencies, licensed fonts, and map assets. Run without a database, use a non-root runtime where supported, provide health checks, and document resource limits, temporary storage, and trusted-caller configuration.
- **Commit message:** `build: package guide API and rendering assets in Docker`
- **Checks:** A clean image starts, answers `/health`, normalizes a sample workbook, and generates a sample PDF. Core generation needs no paid API or runtime source-data database; asset licensing information ships with the service.

### T026 — Measure latency and capacity against the proposed targets

- **Status:** blocked by [T024], [T025]
- **Description:** Benchmark personalized and full guides in the packaged runtime using at least 40 resources/76 services. Record hardware, cold/warm conditions, memory, timings, and bounded concurrency. Address measured bottlenecks where practical and document target misses honestly.
- **Commit message:** `perf: benchmark guide generation and document operating limits`
- **Checks:** Results compare against the proposed ≤5-second personalized and ≤15-second full-guide targets. Supported input/concurrency limits and observed failures are reproducible; unmeasured targets are not presented as guarantees.

### T027 — Write integration, deployment, and demo documentation

- **Status:** blocked by [T024], [T025], [T026]
- **Description:** Complete README/OpenAPI documentation, the versioned schema, curl or independent-client examples, fictional request files, generated demonstration PDFs, and the normalization-to-external-approval workflow. Include install/run instructions, taxonomy, mandatory-set policy, supported coverage, licenses, limitations, and the PRD demo sequence.
- **Commit message:** `docs: add integration examples and deployment guide`
- **Checks:** Another team can follow the documented steps to generate full and personalized PDFs without Excel. Demonstration PDFs are labeled fictional and contain no private source data. Generation date is not described as a resource re-verification date.

### T028 — Review the MVP against the PRD and prepare handoff

- **Status:** blocked by [T027]
- **Description:** Run the documented demo and complete an acceptance matrix linking each P0 requirement to evidence. Prepare final sample PDFs for your review, including grayscale output, and record unresolved real-data/branding/approval dependencies as release limitations.
- **Commit message:** `docs: record MVP acceptance evidence and handoff checklist`
- **Checks:** Your review covers full/personalized generation, filtering, mandatory information, map correspondence, print quality, failure behavior, Excel diagnostics, and independent deployment. A fictional-data demo is explicitly distinguished from production readiness. No deployment, commit, or push occurs as part of this task.

## Production confirmation gates

These gates are required before operational use of real Arrels data. They do not block the fictional MVP demonstration. Completing T029 requires actual supplied or confirmed evidence, not elapsed time or an assumption of approval.

### T029 — Confirm authoritative data, public content, and official assets

- **Status:** blocked by [T001], [T002], [T007], [T013]
- **Description:** Consolidate the remaining questions for you to resolve with Arrels: approved dataset/export or external manifest, public-field allowlist, complete Social Services set and contents, taxonomy, authoritative geography, mandatory general guidance, language handling, page expectations, logo/fonts/brand permissions, and basemap rights. Record supplied answers and provenance without storing private material in public docs.
- **Commit message:** `docs: record confirmed Arrels publication and branding inputs`
- **Checks:** Every production-critical question in PRD §16 has a confirmed answer or an explicit unresolved blocker in this task's notes. Leave this task unfinished while required confirmations are missing. Do not contact Arrels or anyone else without your instruction.

### T030 — Apply confirmed production configuration and revalidate

- **Status:** blocked by [T028], [T029]
- **Description:** Apply the confirmed mandatory-service policy, public mapping, labels, approved guidance, official branding, licensed assets, and supported production language behavior. Validate a real approved snapshot locally, correct any affected mapping/rendering behavior, and document the operational handoff.
- **Commit message:** `feat: apply approved Arrels content and production configuration`
- **Checks:** Only confirmed approved public records appear; the complete mandatory block is enforced; the actual workbook/export path and real print output pass review. Run affected regressions and record outstanding operational limitations. Keep private inputs and generated real-data artifacts out of version control unless explicitly approved; deployment and pushing remain manual.

## P1 — subsequent enhancements

### T031 — Support explicit individual resource selection (FR-16)

- **Status:** blocked by [T028]
- **Description:** Extend the request contract and selection model with explicit resource IDs. Define how resource selection combines with service/district filters; retain the complete eligible Social Services block and actionable errors for unknown or ineligible selections.
- **Commit message:** `feat: support individual resource selection`
- **Checks:** Contract documentation and domain/API tests cover selection combinations, empty selections, unknown IDs, and mandatory-service protection. Existing clients remain compatible.

### T032 — Add compact and extended layouts (FR-17)

- **Status:** blocked by [T028]
- **Description:** Introduce layout options using the same composition model. Define which optional presentation details differ while preserving access instructions, map usability, mandatory content, and readable typography.
- **Commit message:** `feat: add compact and extended guide layouts`
- **Checks:** Both layouts pass long-content, full-guide, and grayscale review; compact mode never clips essential conditions or relies on excessive font shrinking.

### T033 — Add QR links to current approved digital information (FR-18)

- **Status:** blocked by [T028]
- **Description:** Define approved public link sources and add optional QR codes to the template. Validate link schemes and QR print size; use links as supplementary access to current information.
- **Commit message:** `feat: add optional QR links to approved digital resources`
- **Checks:** Printed codes scan reliably and resolve to configured approved destinations. All practical information remains usable offline, and QR generation never fetches arbitrary caller URLs.

### T034 — Add women-specific and pet-access filters (FR-19)

- **Status:** blocked by [T028]
- **Description:** Extend the contract and pure selection logic with explicit women-specific/pet criteria. Document semantics for unknown values and service-specific schedules, preserving mandatory Social Services inclusion.
- **Commit message:** `feat: filter women-specific services and pet access`
- **Checks:** Tests cover true/false/unknown values, combined criteria, differing service schedules, and Social Services exemptions. Matching does not imply availability beyond approved source wording.

### T035 — Support additional approved languages (FR-20)

- **Status:** blocked by [T028]
- **Description:** Add translation catalogs for template labels and an explicit mechanism for supplying approved language variants of resource facts. Define fallback/error behavior for missing approved translations and verify fonts across supported languages.
- **Commit message:** `feat: support approved multilingual guide content`
- **Checks:** Unsupported languages and incomplete translations produce documented behavior; schedules/access facts are never silently machine-translated. Multilingual PDFs preserve print legibility and existing Spanish behavior.

### T036 — Expose HTML previews using the shared document model (FR-21)

- **Status:** blocked by [T028]
- **Description:** Define and implement a documented preview contract using the same selection, mandatory validation, composition model, and templates as PDF generation. Resolve controlled map/font assets safely for the preview response.
- **Commit message:** `feat: expose HTML previews from shared guide composition`
- **Checks:** Preview and PDF use identical selected facts and map identifiers; validation, escaping, privacy, and asset restrictions apply equally. Document any browser-versus-print pagination differences.

## P2 — future interactive editor

### T037 — Define editor scope and integration contract (FR-22)

- **Status:** blocked by [T031], [T032], [T035], [T036]
- **Description:** Specify the standalone editor's live preview, individual selection, language/layout controls, section order, and print flow. Decide whether draft document configurations are in scope and where they belong without introducing a second resource database or approval system.
- **Commit message:** `docs: define interactive guide editor scope and contracts`
- **Checks:** Your review approves the editor's flows and acceptance criteria before implementation. Presentation settings are distinct from immutable approved resource facts; any hosting/authentication/persistence needs are explicit.

### T038 — Implement the agreed interactive editor (FR-22)

- **Status:** blocked by [T037]
- **Description:** Build the editor approved in T037, integrating canonical requests, previews, and PDF download. Implement only the agreed presentation controls and draft behavior; keep resource facts and publication approval in the authoritative upstream workflow.
- **Commit message:** `feat: add interactive guide composition editor`
- **Checks:** An end-to-end review covers selection, preview, layout/language controls, section ordering, validation errors, and final PDF download. Mandatory Social Services remain enforced through every editor flow.
