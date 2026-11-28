# Canonical JSON contract — schema 1.0

**T004 status:** Accepted on 2026-11-28 through your instruction to commit and push. This refines the provisional T001 contract; it does not confirm Arrels taxonomy or publication approval.

The framework-independent artifacts are in [schemas/v1](../../schemas/v1/):

- [Dataset](../../schemas/v1/dataset.schema.json)
- [Generation request](../../schemas/v1/generate-guide-request.schema.json)
- [Validation response](../../schemas/v1/validate-guide-response.schema.json)
- [Normalization response](../../schemas/v1/normalization-response.schema.json)
- [Error envelope](../../schemas/v1/error-response.schema.json)
- [Type/district registry](../../schemas/v1/taxonomy.json)

Schemas use JSON Schema Draft 2020-12. Their URN identifiers identify artifacts; they are not deployed HTTP endpoints. No new endpoint is introduced by T004. `/v1/guides/validate`, `/v1/guides/pdf`, and `/v1/normalize/excel` remain later tasks.

T016 now exposes the [validation HTTP endpoint](validation-http.md) using this
canonical request and the added validation-response schema. Schema-only
validation remains separate from shared mandatory/selection/map prerequisites.
PDF download and normalization endpoints remain subsequent tasks.

## Wire rules and validation boundaries

Use camelCase field names exactly as exported in the schemas and PRD. Unknown fields are rejected at every modeled object level, including internal contact fields and snake_case alternatives. Strings, booleans, arrays, and numbers are checked without coercing numeric identifiers, string booleans, or string coordinates. IDs are opaque case-sensitive strings: resource IDs must be unique across a dataset, service IDs within a resource. The same service ID may occur at another resource. No IDs are assigned or merged by these models.

Canonical records require explicit active and publication states. Services require explicit `directAccess`, accepting `true`, `false`, or `null`; unknown does not become false. If an appointment/women/pet object is supplied, its boolean-or-null field must be explicit too. Optional text/link/contact objects may be omitted or null. Required and supplied optional text must be nonblank; approved content is preserved exactly, including surrounding spaces, line breaks, exceptions, and Catalan wording. The validator never translates, summarizes, or rewrites source facts.

Every resource requires a name, address, district, finite numeric latitude/longitude within WGS84 ranges, and at least one structurally valid service. Every service requires a nonblank schedule. Service `types` is required but may be empty; category-only matching remains possible. Types must belong to the service's category and cannot repeat. Filters accept registry identifiers only and reject repeated selections. Empty/omitted filter arrays mean unrestricted dimensions under the later T010 selection rules; category/type combinations in filters are alternatives, so they need not belong to the same category.

`schemaVersion` must be `"1.0"`. Dataset language is `"ca"` or `"es"`; template language is `"es"`. Options default to Spanish labels, A4, and color. Omitted filters/options become default objects; explicit null for those objects is rejected. `sourceUpdatedAt`, if supplied, must be an actual RFC 3339-style date/time with seconds and a `Z` or `±HH:MM` offset; fractional seconds are supported. Its supplied string is preserved. It describes the caller's snapshot, not a resource approval date.

Public URLs must be absolute HTTP(S) URLs without credentials or whitespace; syntax validation does not fetch them or authorize renderer access. Email validation checks syntax without deliverability lookup. Public contact strings are preserved, not copied from private workbook contact columns. T023 still owns rendering/network protections and the deployment trust boundary.

**Schema-valid does not mean eligible or render-ready.** Draft/inactive records and unknown/referral-only access can be represented in a valid dataset. T008 determines public eligibility; T009's [mandatory validator](mandatory-services.md) enforces the server-configured complete mandatory set before projection and selection. District/coordinate agreement, actual Barcelona map coverage, source accuracy, public approval, and renderer readiness are not established by these models. Empty datasets are structurally valid but cannot satisfy the mandatory policy. These distinctions keep validation from inventing institutional approval.

JSON Schema describes field types, enums, bounds, required fields, and formats. Runtime checks additionally enforce nonblank text, ID/list uniqueness, category/type membership, valid calendar timestamps, URL credential/whitespace restrictions, and email syntax. External JSON Schema validators must enable format checks and implement the documented cross-field rules to match runtime validation fully. Pydantic's [strict mode](https://docs.pydantic.dev/latest/concepts/strict_mode/) and [custom validators](https://docs.pydantic.dev/latest/concepts/validators/) underpin the implementation.

## Registry refinements after the source audit

All T001 category IDs and ten district slugs remain unchanged. The [T002 audit](../data/legacy-source-audit.md) exposed choices missing from its initial type list. T004 adds the following provisional identifiers so approved upstream records can distinguish them. Acceptance of T004 establishes these technical identifiers for the demonstration contract; final Arrels mappings and labels remain T029 work.

| Category | Added type IDs | Reason |
| --- | --- | --- |
| `food` | `snack` | The form offers Berenar separately from breakfast/lunch/dinner. |
| `employment` | `cv_preparation`, `employment_guidance`, `computer_internet_access` | Preserve distinct CV, guidance, and computer/internet choices instead of collapsing them into job search. |
| `advice` | `healthcare_guidance`, `aggression_discrimination_support`, `gender_violence_support` | Preserve distinct guidance topics without representing them as medical treatment. |
| `healthcare` | `healthcare_access` | Distinguish assistance accessing healthcare from `medical_assistance`. |

The complete registry is machine-readable in `taxonomy.json` and checked against the service/category literals. These IDs do not automatically infer what historical free text means. Ambiguous/unknown legacy values still require normalization diagnostics and external review. SIS/SAIER/CUESB role IDs remain fictional-policy vocabulary; the conflicting printed mandatory block remains unresolved. Any future identifier changes require an explicit registry/contract review.

## Candidate output and external approval

`NormalizationResponse` is explicitly tagged `kind: "normalization_candidates"`. Its separate candidate dataset permits missing names, locations, IDs, schedules, active states, and access information. Source rows are Excel row numbers (at least 2). Known fields, when supplied, still obey primitive/enum/bounds checks; unresolved invalid values are represented by null/missing fields with diagnostics, not silently repaired.

Candidate publication states can be null, `draft`, or `pending_review`; `published` is disallowed. No active/approved state is invented by defaults. Candidate location links may be retained after syntax validation, while private contact values and unverified links stay outside public candidate fields. Repeated unresolved identities can remain candidates for review without being merged. Conflicting category/type meanings must generate issues in the later adapter; the incomplete candidate model deliberately does not run canonical cross-field checks.

Candidate resource provenance and missing canonical fields prevent treating candidate output as a ready generation request. There is no promotion helper or implicit conversion. The external reviewer must resolve required details, assign stable identities, remove restricted provenance, and explicitly approve public/active/access information before supplying canonical records. Eligibility and mandatory validation still follow that step.

## Field-level diagnostics

`validate_generation_request(payload)` in `app/domain/validation.py` returns `GenerateGuideRequest` or raises `InvalidGuideRequest`. The exception's `response` is an `ErrorResponse`; it contains the stable top-level code `INVALID_REQUEST` and actionable issues. It does not assign HTTP status codes or parse malformed JSON; T016 will own the HTTP mapping and 400/413/415/422/500/503 behavior.

Each issue has `field`, `code`, `message`, and `severity`. `field` is an RFC 6901 JSON pointer using wire names and array indexes, e.g. `/dataset/resources/0/services/0/schedule`; the empty pointer means the root. Escape `~` as `~0` and `/` as `~1`. Normalization pointers are relative to its `dataset` object (e.g. `/resources/0/location/district`), and may include restricted `sourceRow`/`sourceColumn` provenance. Public generation diagnostics never attach workbook provenance.

| Code | Meaning |
| --- | --- |
| `REQUIRED_FIELD` | Missing required field; no value is invented. |
| `UNKNOWN_FIELD` | Unsupported object key, including private/unmodeled fields. |
| `UNKNOWN_VALUE` | Unsupported version, language, category/type/district, status, or option. |
| `BLANK_TEXT` | Text contains only whitespace. |
| `INVALID_FORMAT` | A string does not match the required format. |
| `OUT_OF_RANGE` | A numeric bound is exceeded. |
| `DUPLICATE_VALUE` | Repeated ID within its scope or repeated type/filter selection. |
| `TYPE_CATEGORY_MISMATCH` | A service type belongs to another category. |
| `INVALID_URL`, `INVALID_EMAIL`, `INVALID_TIMESTAMP` | Syntax or semantic validation failed. |
| `INVALID_FIELD` | Other type/constraint failures; use the schema at the identified field. |

The conversion deliberately omits rejected values, exception contexts, raw third-party error messages, and documentation URLs. Do not log raw Pydantic errors or payloads. Example normalization-specific issue codes are illustrative; the adapter's detailed codes arrive with normalization tasks.

## Examples and review commands

[valid-request.json](../../examples/contracts/valid-request.json) is a fictional **schema** example, not an eligible generation fixture: it deliberately has unknown direct access and lacks the complete mandatory block. [invalid-request.json](../../examples/contracts/invalid-request.json) demonstrates invalid geography/district data, a missing schedule/longitude, and string access. [normalization-candidates.json](../../examples/contracts/normalization-candidates.json) demonstrates incomplete candidates and row diagnostics. Full/demo acceptance datasets remain T005.

From the activated development environment:

```sh
python -m scripts.export_schemas --check
python -m pytest -W error
python -m ruff check .
python -m ruff format --check .
```

After intentional model/registry changes, run `python -m scripts.export_schemas`, review the generated JSON changes, then run the checks above. Generated artifacts live in the repository; wheel/container asset distribution will be addressed with deployment packaging. Canonical examples contain only fictional facts and no real private workbook data.
