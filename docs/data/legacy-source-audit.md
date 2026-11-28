# Legacy sources and Excel normalization mapping

- **Task:** T002
- **Audit date:** 2026-11-28
- **Status:** Accepted on 2026-11-28 through your instruction to commit and push; no adapter implemented.
- **Basis:** Local files in `resources/`, [PRD](../../PRD.md), and [T001 decisions](../decisions/001-mvp-architecture-and-contract.md).

This audit records source structure and proposes candidate transformations. It does not establish publication approval, real-world accuracy, public-field permission, or current service availability. No live sites were queried. The saved questionnaire is a snapshot; its labels may differ from historical spreadsheet exports.

## 1. Source inventory and method

| Local source | Inspection | Relevant evidence |
| --- | --- | --- |
| `resources/BDD Recursos - Guia de carrer.xlsx` | ZIP/XML workbook structure, headers, stored values, formulas, and aggregate counts | One worksheet, `Respostes Formulari`; the detailed mapping is below and the [column inventory](legacy-excel-columns.md) lists all 172 positions. |
| `resources/jotoform.html` | Saved HTML question IDs, labels, address sublabels, and offered choices | Explicit service/access questions; internal contacts; six healthcare address blocks; no publication approval workflow. |
| `resources/Guia de carrer_br.pdf` | Both pages rendered and visually inspected with local PDFKit | Two large landscape pages, 2160 × 1698.48 pt; directory/cover and city map. Neither page yielded extractable text through PDFKit. Treat it as a visual reference, not a text dataset. |
| `resources/EN Hack-the-Map_Arrels-Challenge_Street-Guide_EN.pdf` | Text inspected across all 13 pages | Block 3 minimum requirements on p. 8; extended print features p. 9; language/accessibility p. 10; branding, privacy, sustainability and demo expectations p. 11. |

Source fingerprints (SHA-256) make this mapping specific to the inspected versions:

```text
BDD Recursos - Guia de carrer.xlsx
29afa4a0fa3876776d08d08892542a3493df639a18e9ccfb1144c0fa06a03af0
EN Hack-the-Map_Arrels-Challenge_Street-Guide_EN.pdf
c985235085c0bbfc723f75d89478fea44e74271765b168e28463abdbc1535ad1
Guia de carrer_br.pdf
6561a9734a178baf2f18d9b639da97629b2d621b8cd16f8bc6119e0a6d263d7d
jotoform.html
8e094241fd7dbb9003534e960ce5f33243928ae7aeb78b635ad014a8d0d1a91d
```

Only field labels, form choices, and aggregate structural observations are reproduced here. Private cell values, raw records, internal workbook metadata, contact details, submission IDs, and edit-link values are excluded.

## 2. Workbook facts and ingestion hazards

| Observation | Import consequence |
| --- | --- |
| Header row 1 spans A–FP: 172 columns, 170 distinct header strings | Bind by sheet + column position + expected header. Never build a header-keyed dictionary that overwrites duplicates. |
| 222 populated submission rows, rows 2–223; stored dimension is `A1:FP1000` | Ignore formatting-only rows; do not mistake the worksheet dimension for the submission count. |
| Saved AutoFilter covers only `A1:FP80`; 58 populated rows are hidden | Read all populated rows, including hidden ones. Hidden state and filter inclusion are not approval signals. |
| Numeric submission dates range from 2022-03-18 through 2026-08-18 | Convert using the workbook's date system; submission time is not approval or last verification time. |
| 157 distinct nonempty name strings after trimming/case folding and preferring FN over C | These are name strings, not verified organization/location identities. Repeated names and historical submissions need review, not automatic merging. |
| Exact duplicate header `Quin dies i horaris obriu? 8` at CN and DO | CN belongs to the older Other block; DO to the first healthcare location. Header text alone cannot identify the service. |
| Exact duplicate header `Cal demanar cita prèvia? 9` at CP and FF | CP belongs to Other; FF to healthcare. |
| 444 formula cells: 222 `TEXT` formulas in FO and 222 `HYPERLINK` formulas in FP | Read cached values without evaluating formulas; cached FO values are stored as strings. Preserve them as strings and flag missing cache/precision concerns; never open or execute edit links. |
| No dedicated district, active, approval, or publication-status columns | External approval/mapping is required. Do not invent these facts from row visibility, dates, names, or presence of service details. |
| CV is empty; CW is populated in 11 rows | Social Services classification is a historical hint, not proof of the mandatory set, access eligibility, or public wording. |

If sheet/column/header checks fail on another workbook, return a layout-version diagnostic rather than silently shift the mapping. Header suffix numbers are export collision suffixes, not stable question IDs or category identifiers. The current form IDs below are semantic cross-references inferred from labels and section context; this workbook does not embed a verified question-ID mapping.

## 3. Identity, location, and privacy mapping

| Columns | Observed meaning / current form cross-reference | Candidate handling |
| --- | --- | --- |
| A | Submission date | Restricted provenance. Never use as approval or overwrite `sourceUpdatedAt` without an authoritative snapshot policy. |
| B | Caller, form q1 | Private; exclude from canonical public fields and public diagnostics. |
| C, FN | Original name q2; revised-name selection q258 | Candidate `name`; FN is the proposed preference only when nonblank and consistent with C. Different names produce an identity conflict; preserve both privately for review. Neither creates a stable public resource ID. |
| D | Address q94 `addr_line1` | Candidate `location.address`, subject to validation and public approval. |
| E | `No Label`; q94 `addr_line2` is labeled directions in the saved form | Proposed `location.directions` only after checking content. It also contains at least one URL-like and one coordinate-like value: do not blindly copy the column as directions. |
| F | Export `Ciutat`; saved q94 `city` sublabel is postal code | Historical address metadata. Do not use as district/city without validation; no direct canonical field. |
| G | Export `Estat / Província`; q94 `state` is coordinates | Primary coordinate candidate. Of 188 populated cells, 171 match a simple decimal latitude/longitude pair and 6 contain URLs; the remaining forms need diagnostics/explicit parsing. Pattern match alone does not verify location. |
| H | Export postal code; saved q94 `postal` is a hidden Maps-link slot | Ambiguous historical metadata (83 populated cells, no HTTP URL matches). Do not assume all values are Maps links or postal codes from either label alone. |
| I | Country; empty in this copy | No direct canonical field; no inferred district or coordinate. |
| J, K | Contact person q199; contact email q200 | Internal by default. Do not map K to `publicContact.email` without an explicit public approval mapping. |
| L | Other addresses q95 | Preserve as candidate location notes; do not assign all services to an additional address or geocode arbitrary text silently. Split verified locations in T019. |
| FG | Standalone Maps link q251 | Proposed `location.googleMapsUrl` after scheme/content validation. Prefer this explicit field when valid; conflicting location sources require review. |
| FO, FP | Submission ID; edit link | Restricted provenance only. Do not use a submission ID as proof of stable organization/location identity. Never include either in public guides. |

No dedicated public phone, website, or public-email columns were identified. Do not fill `publicContact` from internal contact fields. Keep it absent unless a trusted approved input explicitly supplies it. Text fields may incidentally contain private details; approving a column is not proof that every historical cell is public.

District IDs follow T001. Resolve them from verified coordinates and approved boundary data (T007), or an external approved mapping; do not infer district from F/G/H headers or a Maps viewport center. The renderer must not silently geocode missing coordinates or treat navigation links as validated coordinates.

## 4. Service-group mapping

Each row can produce multiple service candidates. The following table covers every original thematic block, with appended pet schedules explicitly attached. A dash means no dedicated field was found; it does not mean false/no. `availability` means the source's offered-service answer, not `active` or publication approval.

| Category | Availability / description | Explicit referral | Types or practical details | Schedule | Appointment answer / instructions | Women answer / details | Pets answer / schedule | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `sleep` | M (q98) | O (q176) | P waiting list (q99) | N (q6) | Q/R (q100/q101) | S/T (q102/q103) | U/CX (q104/q210) | V (q13) |
| `day_rest` | W (q150) | — | — | X (q113) | Y/Z (q123/q114) | AA/AB (q149/q115) | AC/CY (q137/q211) | AD (q116) |
| `food` | AE (q131) | AF (q201) | AG meals (q119); AI food type (q121); AJ eat-in/takeaway (q198) | AH (q120) | AK/AL (q124/q133) | — | AM/CZ (q138/q212) | AN (q118) |
| `hygiene` | AO (q134) | AP (q202) | AQ (q139) | AR (q36) | AS/AT (q125/q135) | AU/AV (q39/q136) | AW/DA (q140/q213) | AX (q141) |
| `employment` | AY (q144) | AZ (q203) | BA types (q145), BB description (q46), BC prerequisites (q146) | BD (q48) | BE/BF (q147/q148) | BG/BH (q51/q52) | BI/DB (q151/q214) | BJ (q152) |
| `storage` | BK (q153) | BL (q204) | BM duration/correspondence (q154) | BN (q58) | BO/BP (q155/q156) | — | BQ/DC (q157/q215) | BR (q158) |
| `advice` | BS (q160) | BT (q205) | BU (q161) | BV (q66) | BW/BX (q162/q163) | BY/BZ (q69/q70) | CA/DD (q164/q216) | CB (q165) |
| `addiction_support` | CC (q166) | CD (q206) | CH consumption-space details (q78) | CE (q75) | CF/CG (q167/q168) | CI/CJ (q79/q80) | CK/DE (q169/q217) | CL (q170) |
| `other` | CM description (current q84 asks what service, not availability) | CO (q207) | Preserve CM wording; no automatic type inference | CN (q85) | CP/CQ (q171/q172) | CR/CS (q88/q89) | CT/DN (q173/q218) | CU (q174) |
| `healthcare` | DF (q223) | DM (q226) | FE health-card requirement (q246) | Per-location table below | FF (q248); no separate appointment-instructions field found | — | — | Per-location notes below |

CV/CW classify SIS/SAIER/CUESB; current form q209 has those three organization choices. CV is explicitly marked internal in its header, so use classifications only as restricted hints for external review. No dedicated Social Services schedule/access block was identified. Do not repurpose the Other block or an organization name into approved mandatory content automatically.

The appended pet schedule DN belongs to **Other** (q218), not healthcare. The saved healthcare section has no pet-access question. Referral column DM belongs to healthcare even though its exported header has suffix `5`. These are examples where neighboring columns and numeric suffixes are misleading.

### Healthcare locations and historical address subfields

The current form permits six healthcare address blocks. Treat each populated verified address as a separate physical resource with a healthcare service. Shared DF/DM/FE/FF answers apply to the healthcare section only where the source wording supports it; missing per-location data is not silently copied from another site.

| Slot / address question | Address | Directions or historical address-line-2 value | Coordinate candidates (`city`, hidden `state`) | Legacy link (`postal`) / country | Schedule / notes | Explicit standalone Maps link |
| --- | --- | --- | --- | --- | --- | --- |
| 1 / q228 | DG | DH | DI, DJ | DK / DL | DO (q229), DP (q230) | FH (q252) |
| 2 / q233 | DQ | DR | DS, DT | DU / DV | DW (q232), DX (q231) | FI (q253) |
| 3 / q234 | DY | DZ | EA, EB | EC / ED | EE (q235), EF (q236) | FJ (q254) |
| 4 / q241 | EG | EH | EI, EJ | EK / EL | EM (q239), EN (q237) | FK (q255) |
| 5 / q242 | EO | EP | EQ, ER | ES / ET | EU (q240), EV (q238) | FL (q256) |
| 6 / q245 | EW | EX | EY, EZ | FA / FB | FC (q244), FD (q243) | FM (q257) |

In slot 1, DH's exported header is `Enllaç a Google Maps`, whereas current q228's `addr_line2` is labeled directions. Preserve this discrepancy as a mapping diagnostic until the value is classified; a URL is not prose directions. DI's header and current `city` sublabel both indicate coordinates; DJ's similar hidden field is empty in this workbook. Among 16 populated DI cells, 13 match a simple decimal coordinate pair. Do not choose coordinate order or a preferred source solely by header suffix.

All six slots are structurally mapped; this audit does not certify that all contain complete, approved render-ready records. Additional Maps columns FI–FM are empty in this copy; FH has 14 populated URL-like values. Validate links and coordinates independently, reporting contradictions instead of overriding one with the other.

## 5. Normalization semantics and proposed coverage

| Source condition | Candidate transformation / diagnostic |
| --- | --- |
| Explicit `Sí, d'accés directe` with no contradictory referral requirement | Candidate `directAccess: true`; publication/active status still requires external authority. |
| Explicit referral-only availability or referral required | Candidate `directAccess: false`; if availability says direct, report `CONFLICTING_ACCESS_CONDITIONS` and leave unresolved rather than choose one answer silently. |
| Plain `Sí` to offering a service (notably day rest), blank access, or free-text Other description | Service existence is not direct-access evidence. Use `directAccess: null` until explicit trusted evidence resolves access. A separate explicit no-referral answer can supply access evidence when consistent with the rest of the record. |
| `No` availability with populated details | Flag conflicting existence/details; do not silently publish a service from its schedule. Blank availability is unknown, not equivalent to `No`. |
| Appointment `No`, or `No, però...` | `appointment.required: false`, preserving any preliminary educator discussion as access instructions. |
| Explicit appointment-required choice | `appointment.required: true`; preserve booking channel/timing instructions verbatim. Healthcare FF may contain all available instructions because it has no separate instructions column. |
| Other/unknown appointment, women, or pet answer | Preserve details and use `null` for the unresolved boolean. Blank is never false. |
| Animal must remain at the door | `pets.allowed: false` for entry; preserve the exact exception in details. Do not treat it as full pet access. |
| Waiting lists, food restrictions, registration documents/languages, health-card needs, consumption-space conditions | Preserve as approved access conditions/observations, with source-field provenance. Do not drop them because the canonical schema has no dedicated boolean. |
| Multiple types with a shared approved schedule/conditions | Multiple type IDs may be retained on one service. Split only where source evidence supports separate schedules/conditions; do not manufacture type-specific hours from free text. |
| Historical duplicates or conflicting names/locations | Return candidate records with restricted provenance and conflict diagnostics. Do not pick the newest row or merge by name alone. Stable public IDs require an approved identity mapping. |
| Absent active/publication state or missing approval manifest | Incomplete/unapproved candidate, never automatically `active: true` and `published`. External review is separate from normalization. |

The following type mappings are supported by **form vocabulary**, not claims that every row uses those choices. Legacy spelling variants/free-text combinations require explicit dictionaries and diagnostics in T020.

| Category | Form choices with a T001 type mapping | Unresolved or additional choices |
| --- | --- | --- |
| `sleep`, `day_rest` | Shelter → `shelter`; day center → `day_center` from section meaning | No evidence of subtype-specific hours beyond supplied wording. |
| `food` | Esmorzar → `breakfast`; Dinar → `lunch`; Sopar → `dinner` | **Berenar** is an explicit choice missing from T001; propose `snack` before freezing T004. Hot/cold food and eat-in/takeaway remain practical details. |
| `hygiene` | Dutxes → `shower`; Rober → `clothing`; Perruqueria → `haircut`; Bugaderia → `laundry` | `other` choice/free text requires review, not automatic `other_assistance`. |
| `employment` | Buscar feina → `job_search`; Cursos i/o formació → `training` | CV preparation, employment guidance, computers/internet are distinct offered choices. Propose reviewed new IDs rather than silently equating all with job search. |
| `storage` | Explicit storage-duration choices → `luggage`; Rebre correspondència → `correspondence` | Duration/night-only/collection conditions must remain visible. Do not infer luggage storage from correspondence alone. |
| `advice` | Jurídic/legal → `legal_advice`; Situació administrativa → `administrative_advice`; Orientació social → `social_advice` | Health orientation, aggression/discrimination, and gender violence require approved distinct types or explicit candidate diagnostics; do not relabel them as medical treatment. |
| `addiction_support` | Section meaning supports `addiction_support` | Do not infer `addiction_treatment` from organization/category alone. Consumption-room answers are relevant details and may need future taxonomy. |
| `healthcare` | Section meaning supports a healthcare candidate | “Access to healthcare” may mean access assistance rather than medical treatment. `medical_assistance` needs a reviewed mapping based on supplied description. |
| `other` | No safe universal subtype inference from free text | Retain the category and description; empty types plus `SERVICE_TYPE_UNMAPPED` where appropriate until reviewed. |
| `social_services` | q209 classification suggests `sis`, `saier`, `cuesb` roles | Restricted hints only; actual IDs, access, details, and complete mandatory set require T029. |

Proposed importer coverage is all mapped category groups and all six healthcare slots, with diagnostics for unsupported values. A partial candidate response is acceptable; a claim of production-ready import is not. Before T004 fixes the registry, review the additions above against T001. Do not silently extend the accepted contract as part of this documentation task.

## 6. Failure and privacy checklist for adapter tasks

- T018 must enforce workbook/archive limits and expected layout, read all actual records, handle cached formulas without executing them, and preserve identifier strings. Missing formula cache is an explicit diagnostic, not a request to evaluate a workbook.
- T019 must diagnose unresolved/ambiguous locations, coordinate conflicts, additional addresses, and historical identity matches. A Google Maps `@latitude,longitude` viewport is not automatically a service pin. Approved boundary data is still unavailable in this repository.
- T020 must retain free-text conditions and unknown values, distinguish category/type filtering, and explicitly attach all nine pet schedules to the right groups.
- T021 must report contradictions, private-field risks, and unmapped nonempty columns; avoid including raw private values in public errors/logs. A safe diagnostic contains a restricted source row, field/column, stable code, severity, and explanation without copying cell content.
- T022 must return candidates and issues separately from generation. No approval state, public contact permission, complete mandatory block, or authoritative district mapping can be recovered from workbook structure alone.

## 7. Print reference, guidance, and branding inventory

The annual guide's first page is a dense directory with a folded-cover panel, numbered locations reused across categories, practical schedules/conditions, public transport references, and text-backed symbols for women-specific services and pet access. The second page is a city map with the same numbers, district labels, roads, landmarks, and category symbols. Preserve this entry-to-map correspondence while using readable office-print pagination rather than reproducing the leaflet's density.

Guidance topics observed on page 1: general access/appointment/waiting-list cautions; Social Services orientation; municipal dining access; aggression; gender violence; leaving prison; healthcare/emergency orientation. These topics and their approved current wording need an Arrels decision on mandatory inclusion. This audit does not transcribe emergency instructions or imply they remain current.

The printed Social Services section names **SOASS, SAIER, and CAE**, while the questionnaire classification lists **SIS, SAIER, and CUESB**. CUESB also appears elsewhere in the printed guidance. This is a material source discrepancy: neither list alone proves the complete required block. Keep T001's three fictional roles explicitly demonstrative; T029 must confirm current identifiers, any renaming, locations, and mandatory content before production use.

Visible design cues include the Arrels wordmark, burgundy/ochre accents, women/pet symbols, the slogan `#nadiedurmiendoenlacalle`, and the 2026 cover. These are references, not independently licensed assets or measured color/font specifications. No standalone official logo, font files, brand manual, unmarked basemap, district dataset, or approved public export is present among the four supplied files. The challenge references a visual identity document (p. 12), but it was not supplied here.

T013 should use labeled demo assets; T029 must obtain approved logo variants, font names/files and licenses, color values, symbol permissions, guidance wording, and map provenance/attribution. Do not extract the already-marked annual map as the reusable basemap.

## 8. Review and follow-up

T002 is documentation only. It leaves T001's accepted baseline intact and proposes taxonomy refinements for review before T004. The adapter work has not begun, and the mapping is not a substitute for Arrels validation. T002 is done; other tasks still require their remaining dependencies and your explicit pickup.

Review the column inventory, the explicit duplicate-header handling, Other/healthcare distinctions, missing approval/public fields, provisional type gaps, and the Social Services discrepancy. Unresolved institutional decisions remain assigned to Arrels through you in T029; no external contact was made.
