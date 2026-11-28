# MVP architecture and integration decisions

- **Task:** T001
- **Date:** 2026-11-28
- **Status:** Accepted implementation baseline on 2026-11-28 through your instruction to commit and push; external confirmations remain unresolved.
- **Basis:** [PRD](../../PRD.md), especially §§5–9, 11–12 and 16.

This record resolves routine implementation choices for the fictional MVP. It does not confirm Arrels data approval, public wording, brand permissions, map licensing, or measured technical feasibility. T002 audits the actual sources; T006 tests the rendering choices; T029 records external confirmations; T030 applies them. No source audit or feasibility experiment is claimed here.

## 1. Scope and boundaries

Build a standalone, stateless HTTP service that accepts canonical JSON or normalizes legacy Excel candidates. It generates complete or personalized, dynamically paginated A4 portrait PDFs with a mandatory geographical map, generation date, and complete configured Social Services block. Barcelona is the only supported city. The first template supports color and monochrome; readable multiple-page output takes precedence over a fixed page count.

The consumer supplies the authoritative snapshot and handles selection UI, download/display, and printing. The API owns validation, eligibility, service selection, map generation, composition, and rendering. It has no resource database, submission/approval workflow, recipient profiles, account management, public interactive map, or printer integration. Individual resource selection, extra layouts, QR codes, extra language templates, HTML previews, and an editor remain P1/P2 tasks.

Excel normalization returns incomplete candidates and diagnostics for external correction and approval. It never promotes a submission to published status. Candidate models are distinct from render-ready models. Canonical JSON integration never depends on the Excel adapter.

## 2. Implementation baseline

| Area | Decision | Verification or consequence |
| --- | --- | --- |
| API and schemas | Python, FastAPI, Pydantic | Preserve framework-independent JSON/HTTP contracts. Select and pin compatible versions in T003; no version claims here. |
| Excel | openpyxl with explicit column mapping | Mapping follows T002; no heuristic publication or newest-row approval. |
| Domain | Pure validation, eligibility, filtering, and composition modules | No HTTP or renderer dependencies in business rules. |
| Geography | Bundled GeoJSON/basemap assets, Shapely for district geometry, explicit coordinate projection for maps | Asset provenance, projection, coverage, and boundary behavior must be verified in T006/T007. |
| Document | Jinja2 HTML/CSS from a separate composition model | Future preview/editor uses the same selected facts and numbering. Escape source text; do not interpret it as HTML. |
| PDF | WeasyPrint is the first candidate; headless Chromium is the fallback | T006 chooses after checking fonts, selectable text, maps, pagination, and native dependencies. Neither is treated as proven yet. |
| Map | Prefer a reusable, licensed, unmarked Barcelona basemap with dynamic vector markers | No annual-guide map reuse, paid API requirement, or arbitrary runtime URL loading. Exact assets and rendering method remain subject to T006. |
| Runtime and tests | One Docker container; pytest for critical rules and integration | No database; bounded temporary files with cleanup, no dataset/PDF persistence by default. |

Pipeline: input adapter → canonical validation → eligibility and mandatory-set validation → service/district selection → composition model → map and HTML → PDF. Source-specific provenance stays in restricted normalization diagnostics. Public rendering uses explicit public fields only.

Map generation must locate every included physical location. Invalid coordinates, uncovered geography, or unavailable map assets cause actionable failure rather than a success with omitted locations. Use additional maps/insets when distant mandatory locations make a single map unreadable. Stable numbering connects entries and markers across all pages; services at one physical location share a number. T011 will define deterministic ordering and physical-location identity behavior.

## 3. Canonical contract conventions

Use `/v1` HTTP routes and `schemaVersion: "1.0"` with the PRD's dataset/resource/service/request shapes. Required resource fields include a stable ID, name, physical location, active/publication state, and services. Service records retain their own IDs, categories/types, schedules, access state, active/publication state, and optional practical details. A resource represents one physical location; additional organization addresses become separate resources, optionally sharing `organizationId`.

- Resource IDs are unique within a supplied dataset; service IDs are unique within their resource. IDs are opaque, case-sensitive strings, not numbers or display names. Mandatory policy references the `(resourceId, serviceId)` pair.
- Use finite WGS84 latitude/longitude values in their respective geographic ranges. Supported Barcelona coverage is a separate generation prerequisite. District input uses the exact IDs below; verified district resolution belongs to the adapter/upstream system, not a silent geocoder in the renderer.
- Publication status is `draft`, `pending_review`, or `published` independently at resource and service level. Only active, published resources with active, published services whose `directAccess` is explicitly `true` can appear. `null` remains unknown, never false or eligible by inference.
- Preserve approved schedules, conditions, descriptions, exceptions, and appointment/women/pet details verbatim. Do not summarize, translate, or invent missing facts. Required generation details must be present; optional fields can remain absent. T004 defines exact field paths and diagnostic codes.
- `language` describes supplied content; mixed Catalan/Spanish source wording may be preserved. `sourceUpdatedAt`, when supplied, is a timestamp for the snapshot, not proof of individual verification. The generation date comes from the server clock in `Europe/Madrid` and has an unambiguous visible format (`DD/MM/YYYY`).
- Reject unknown schema versions, category IDs, district IDs, filter type IDs, and unsupported options with actionable validation errors. Publish a versioned type registry with the schema. The provisional registry below is extensible through explicit contract updates; unsupported legacy values produce diagnostics, never silent coercion to `other`.

### Category and service-type IDs

These are initial implementation identifiers and proposed Spanish labels, not confirmed Arrels taxonomy. Service type identifiers are globally unique in this registry, so a `serviceTypes` filter is unambiguous without a category prefix. Each type belongs to exactly one category. A service can list multiple types only when the approved wording and conditions support that bundling; independently described services should be separate records.

| Category ID | Spanish label | Initial service-type IDs |
| --- | --- | --- |
| `social_services` | Servicios sociales | `sis`, `saier`, `cuesb` |
| `sleep` | Alojamiento nocturno | `shelter` |
| `day_rest` | Descanso diurno | `day_center` |
| `food` | Alimentación | `breakfast`, `lunch`, `dinner` |
| `hygiene` | Higiene | `shower`, `laundry`, `clothing`, `haircut` |
| `employment` | Empleo | `training`, `job_search` |
| `storage` | Consigna | `luggage`, `correspondence` |
| `advice` | Orientación y asesoramiento | `legal_advice`, `administrative_advice`, `social_advice` |
| `addiction_support` | Apoyo en adicciones | `addiction_support`, `addiction_treatment` |
| `healthcare` | Atención sanitaria | `medical_assistance` |
| `other` | Otros servicios | `other_assistance` |

For the demonstration, the showers/storage scenario uses `serviceTypes: ["shower", "luggage"]`. Selecting the whole `hygiene` category intentionally includes all eligible hygiene services. Empty `types` may represent a categorized service awaiting a more specific approved taxonomy; it matches its category but no type filter. T002 may propose registry changes based on source evidence, to be reviewed before T004 freezes the contract.

### District IDs

Use lowercase ASCII slugs in both `location.district` and `filters.districts`. Labels preserve Barcelona place names; the consumer translates a displayed selection into these IDs. This makes the PRD's free-form district strings precise without adding a new field. Display labels are not aliases accepted by the canonical API; adapters normalize known legacy labels explicitly.

| District ID | Display label |
| --- | --- |
| `ciutat_vella` | Ciutat Vella |
| `eixample` | Eixample |
| `sants_montjuic` | Sants-Montjuïc |
| `les_corts` | Les Corts |
| `sarria_sant_gervasi` | Sarrià-Sant Gervasi |
| `gracia` | Gràcia |
| `horta_guinardo` | Horta-Guinardó |
| `nou_barris` | Nou Barris |
| `sant_andreu` | Sant Andreu |
| `sant_marti` | Sant Martí |

Boundary data, district assignment accuracy, and handling of boundary points still require T007 verification. No canonical `unknown` district value is invented to make incomplete candidates renderable.

## 4. Snapshot selection and mandatory policy

Support both complete approved snapshots and upstream pre-filtered approved selections through the same request shape. A pre-filtered selection must still include the complete mandatory block. The stateless API cannot prove that a caller supplied every ordinary resource; “full guide” means all eligible records in the supplied snapshot. Upstream remains responsible for completeness and currency. A no-match notice refers specifically to the supplied published dataset.

The selection rule for each ordinary service is: eligible AND (category selected OR type selected) AND district selected. Values within each list use OR. If both service lists are empty/omitted, the service criterion is unrestricted; an empty/omitted district list is unrestricted. Include only matching services, not every service offered by a matching resource. Eligible `social_services` services bypass both selection criteria; unrelated services at their locations do not gain that exemption.

Configure a versioned mandatory policy on the server, outside the generation request. A caller cannot shrink it. It contains an explicit, nonempty list of required `(resourceId, serviceId)` pairs and required public content fields. Every pair must exist, belong to `social_services`, satisfy eligibility, and have its required details; otherwise generation fails. Additional eligible Social Services are included too. Do not check completeness by counting resources, matching names, or finding just one Social Services record.

The initial fictional policy, `demo-v1`, will require these pairs in T005/T009:

| Resource ID | Service ID | Fixture role |
| --- | --- | --- |
| `demo-sis` | `social-sis` | Fictional SIS-role example |
| `demo-saier` | `social-saier` | Fictional SAIER-role example |
| `demo-cuesb` | `social-cuesb` | Fictional CUESB-role example |

Each demonstration pair requires resource name, address, district, coordinates, and service schedule and access conditions, in addition to eligibility fields. Names, schedules, and conditions are explicitly fictional. These roles come from the PRD questionnaire summary; this list is not a claim about the real mandatory set, real locations, or their actual direct-access eligibility. Arrels must resolve any conflict between mandatory inclusion and the direct-access rule; the implementation must not silently waive eligibility.

## 5. Languages, settings, and public content

The MVP offers only `options.language: "es"` (also the default), A4 portrait, and `color`/`monochrome` output. Dataset language can be `ca` or `es` for the initial demonstration. Requesting another template language fails explicitly. Spanish template labels do not authorize translating Catalan resource content: retain that content exactly, allowing mixed-language demo output pending Arrels confirmation.

Proposed labels include “Tu guía de recursos”, “Guía completa”, “Fecha de generación”, “Servicios sociales”, and “Página X de Y”. Include `#nadiedurmiendoenlacalle`. The date describes generation, never re-verification of resources. Include approved practical details and public contact fields only. Required general guidance from the annual guide remains unresolved; no emergency instructions are invented or silently treated as approved.

| Setting | Demonstration | Production |
| --- | --- | --- |
| Input | Clearly labeled fictional fixtures; raw workbooks only for restricted normalization | Confirmed approved export/snapshot or externally approved candidates from a trusted caller |
| Mandatory policy | Explicit `demo-v1` pairs above | Explicit Arrels-confirmed identifiers, content requirements, and policy version |
| Branding | Clearly labeled placeholder assets and fictional-document notice | Official assets with confirmed permissions and approved language/guidance |
| Geography | Licensed assets selected and verified in T006/T007; fictional service facts | Verified asset rights/coverage and approved real locations/district assignments |
| Startup | Explicit demonstration mode; never inferred from missing production settings | Require configured mandatory policy, trusted-caller access, and confirmed assets; no fallback to demo policy |

The runtime cannot independently verify institutional approval. Operational ownership must ensure configuration and snapshots are approved. Demo PDFs visibly state that they are fictional and not for navigating to services. Production approval manifests/provenance stay with the trusted integration/deployment configuration; they are not a second resource database or a caller-supplied approval shortcut.

## 6. HTTP and operational contract

Keep the PRD routes: `POST /v1/normalize/excel` (multipart `file`), `POST /v1/guides/validate` (JSON), `POST /v1/guides/pdf` (JSON), `GET /health`, and `GET /docs`. PDF success is binary `application/pdf` with `Content-Disposition: attachment; filename="arrels-guide.pdf"`. Validation does not render and cannot guarantee future renderer availability. Normalization returns candidates plus row/field/code/severity diagnostics; its private provenance never enters a public guide.

Use a consistent machine-readable `error` envelope with a code, message, and optional field-level issues. Preserve PRD meanings: 400 malformed request, 413 configured size limits, 415 unsupported media/format, 422 invalid data or missing prerequisites, 500 unexpected rendering failure, and 503 unavailable required rendering dependency. Incomplete mandatory input uses `MISSING_SOCIAL_SERVICES` with missing/invalid pair diagnostics. Never return an apparently successful partial PDF after a critical map or content failure.

Deploy behind a trusted integration boundary; restrict normalization and internal diagnostics. T023 selects and documents the access mechanism without adding user accounts. Do not log source bodies or private workbook values. Bound uploads/archive expansion, rendering duration, concurrency, and temporary storage. Render escaped text with controlled local fonts/maps; caller URLs may be displayed as validated public links but must not be fetched by the renderer.

Treat ≤5-second personalized and ≤15-second full-guide generation, and at least 40 resources/76 services, as targets to measure in T026. No performance or formal PDF/UA claim is made by this record.

## 7. Unresolved decisions and owners

All entries below are open. “Owner” identifies who must supply an answer, not someone already contacted. You coordinate external confirmations; no external communication is authorized by this task. T029 records evidence and T030 applies it.

| Open question | Answer owner | Interim choice and affected task |
| --- | --- | --- |
| Which records/services are approved, and is a cleaned export or approval manifest available? | Arrels data owner, coordinated by you | Fictional generation fixtures only; T002 audits raw sources, T029 confirms approval. |
| Which contact/details fields are public? | Arrels data/privacy owner | Explicit public allowlist; no internal contacts or source metadata in guides. T002/T021/T029. |
| What is the complete mandatory Social Services set, required content, and treatment of any access conflicts? | Arrels service/content owner | `demo-v1` only; no production completeness claim. T009/T029. |
| What taxonomy, type identifiers, and public labels are approved? | Arrels content owner; implementer proposes mapping | Provisional registry above; T002 evidence and T029 confirmation. |
| Which coordinates/district data are authoritative? | Arrels data owner; implementer verifies geometry | No guessed coordinates/districts; T007/T019/T029. |
| Is an unmarked licensed basemap available, with rights for redistribution and printing? | Implementer verifies licenses; Arrels supplies any existing asset/permission | No provider or asset assumed licensed; feasibility and provenance in T006/T007, confirmation in T029. |
| Which general guidance sections must always appear, and what is the approved wording? | Arrels service/content owner | Do not copy unconfirmed guidance into production. T029/T030. |
| Are readable multi-page A4 guides acceptable, or is one-sheet output required? | Arrels print/operations owner | Readability-first dynamic pagination. T014/T029. |
| Which logo, fonts, colors, slogan usage, and asset permissions apply? | Arrels brand owner | Labeled demonstration placeholders; T013/T029/T030. |
| Is Spanish sufficient, and is preserving Catalan source text in a Spanish template acceptable? | Arrels language/content owner | Spanish labels with untouched Catalan/Spanish facts for demo only. T029/T030. |
| Does the proposed PDF/map approach meet print quality and runtime constraints? | Implementer, reviewed by you | Candidate technology only; T006 verifies before committing to assets/rendering. |
| Who operates the service and supplies trusted production requests? | Deployment/integration owner, coordinated by you | No public unauthenticated production publication boundary assumed. T023/T025/T029. |

## Review checklist

- MVP boundaries and the implementation baseline are explicit; map/PDF choices still have a feasibility gate.
- Categories/types and all ten district identifiers have deterministic contract conventions.
- Complete and pre-filtered inputs use the same stateless API and must supply every configured mandatory pair.
- Spanish labels preserve approved Catalan content; fictional settings cannot silently become production settings.
- Every PRD §16 dependency has an answer owner and an explicit interim assumption, without claiming confirmation.

Acceptance covers this implementation baseline; unresolved production facts still require confirmation. T001 is done and T003 is ready; subsequent task pickup remains manual.
