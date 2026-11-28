# Arrels Street Guide Generation API

**Product requirements document (PRD)**  
**Version:** 0.1 — Hack the Map MVP proposal  
**Product type:** Standalone, API-first document generation service  
**Status:** Proposed; pending confirmation of data and branding dependencies

## 1. Product overview

### Problem

Arrels currently collects resource information through Jotform, reviews it in Excel, and manually transfers approved information into Word for the annual printed street guide and WordPress for the digital guide. This results in duplicated work, infrequent print updates and an inability to produce personalized printed guides.

Many people experiencing homelessness do not have reliable access to smartphones or the internet. The printed guide must therefore be a first-class product, not an afterthought to the digital experience.

### Vision

An Arrels worker should be able to identify a person's immediate needs and the districts of Barcelona they frequent, select the relevant services, and print an accurate, accessible, personalized guide within seconds. The recipient should be able to use the document independently, without internet access.

The service must also generate a complete street guide and support both Arrels' existing Excel-based workflow and any future backend solution.

### Product principles

- **API-first:** Integrate with any frontend or backend through a documented HTTP contract.
- **Source-agnostic:** Normalize legacy Excel and accept standardized JSON from future systems.
- **Stateless:** Do not own or duplicate Arrels' authoritative resource database.
- **Trustworthy:** Generate public guides exclusively from approved, active, public, direct-access information.
- **Paper-first usability:** Prioritize legibility, geographical orientation and practical information over decorative design.
- **Sustainable:** Use open or affordable technology, minimize operational dependencies and make deployment and maintenance straightforward.

### Primary user journey

1. An Arrels worker identifies the services a person needs (e.g. showers and luggage storage).
2. The worker selects the districts where the person normally spends time (e.g. Ciutat Vella and Sant Martí).
3. The consuming application supplies approved resource information and selection criteria to the generation API.
4. The API selects the relevant services, always includes Social Services, generates a map and composes a printable PDF.
5. The consuming application downloads or displays the PDF and the worker prints it.
6. The recipient uses the guide without needing a digital device.

Steps 1, 2 and 5 are primarily responsibilities of the consuming application; the standalone service owns step 4 and supports the data ingestion in step 3.

## 2. Scope

| In scope | Out of scope |
| --- | --- |
| PDF generation and download response | Resource management backoffice |
| Legacy Excel adapter | Replacing Jotform or collecting submissions |
| Canonical JSON input and validation | Maintaining the authoritative database |
| Service-type and district filtering | Human review, approval and publishing workflow |
| Mandatory Social Services inclusion | Interactive public-facing map |
| Static geographical map generation | User account management |
| Automated document composition and pagination | Recipient profiles or personal information |
| Accessible, branded, print-ready output | Interactive document editor (later phase) |
| Documented integration contracts and deployment | Direct management of physical printers |

The service directly implements Block 3 of the Arrels challenge and provides an integration boundary for Blocks 1 and 2.

## 3. Existing data and reference materials

### 3.1 Super Excel

**Source:** `BDD Recursos - Guia de carrer.xlsx`

The workbook is a historical, denormalized collection of questionnaire submissions, not a clean published dataset. The original inspection identified 222 submission records, 172 columns, a worksheet named `Respostes Formulari`, and submissions dated between March 2022 and August 2026. The official challenge describes the current guide as containing 40 resources and 76 basic services; these are not equivalent to the raw submission counts.

| Column range | Content |
| --- | --- |
| A–L | Submission date, organization, address and contact details |
| M–V | Overnight accommodation |
| W–AD | Daytime rest |
| AE–AN | Food |
| AO–AX | Hygiene |
| AY–BJ | Employment assistance |
| BK–BR | Belongings storage |
| BS–CB | Advice and guidance |
| CC–CL | Addiction support |
| CM–CU | Other services |
| CV–CW | Social Services classification |
| CX–DE | Additional pet-access schedules |
| DF–FM | Healthcare, additional locations and newer fields |
| FN–FP | Alternative organization name and submission metadata |

**Implications:**

- Multiple historical submissions may refer to the same organization.
- One submission contains multiple service-specific column groups.
- Repeated column names and appended fields require explicit mapping.
- Coordinates can appear in `Estat / Província`.
- Some services require referrals; availability answers may conflict with detailed answers.
- There is no dedicated district or explicit publication-status column.
- Internal contacts, caller names, submission IDs and edit links are not public document content.
- The most recent submission is not necessarily the most recent approved information.

### 3.2 Jotform

**Sources:** `jotoform.html`; [current questionnaire](https://form.jotform.com/213323119446349).

The form describes the organization, address, coordinates, Google Maps link and internal contacts, then collects information for individual services. Service fields include direct access versus referral requirements, free-text opening hours, appointments and instructions, women-specific services and schedules, pet access, service-specific details, exceptions and restrictions. Healthcare can involve multiple locations.

The questionnaire explicitly identifies three Social Services organizations:

- SIS — Social Inclusion Service.
- SAIER — Assistance Service for Immigrants, Emigrants and Refugees.
- CUESB — Social Emergencies and Urgent Care Centre.

Use the questionnaire to interpret legacy spreadsheet columns. Direct Jotform integration is not required for the MVP.

### 3.3 Annual printed guide

**Source:** `Guia de carrer_br.pdf` (2026 edition, two pages).

- Page 1 is a thematic resource directory with addresses, hours, conditions, icons and practical guidance.
- Page 2 is a city-wide map with numbered resource markers, district names, major roads and landmarks.
- A physical location uses a consistent numerical identifier across service categories and the map.
- The directory includes guidance on aggression, emergencies, gender-based violence, healthcare and leaving prison.

Preserve these useful conventions, but do not reproduce the dense large-format leaflet verbatim. Personalized guides should be suitable for ordinary office printing. Confirm which general guidance sections must be included with Arrels.

## 4. Functional requirements

**P0:** Hackathon MVP target. **P1:** Subsequent enhancement. **P2:** Future extension.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-01 | Accept canonical JSON resource data | P0 |
| FR-02 | Import and normalize the existing Excel format | P0 |
| FR-03 | Generate a complete printable guide | P0 |
| FR-04 | Filter services by category/type and district | P0 |
| FR-05 | Support multiple services per resource | P0 |
| FR-06 | Always include Social Services | P0 |
| FR-07 | Include only approved, public, active, direct-access data | P0 |
| FR-08 | Generate an accurate, legible geographical map | P0 |
| FR-09 | Link map markers to resource entries | P0 |
| FR-10 | Include schedules, addresses and access conditions | P0 |
| FR-11 | Automatically handle document layout and pagination | P0 |
| FR-12 | Display document generation date | P0 |
| FR-13 | Support Arrels branding and monochrome printing | P0 |
| FR-14 | Return actionable validation errors | P0 |
| FR-15 | Provide documented, framework-independent HTTP endpoints | P0 |
| FR-16 | Support individual resource selection | P1 |
| FR-17 | Offer compact and extended layouts | P1 |
| FR-18 | Include QR codes linking to current digital information | P1 |
| FR-19 | Filter by women-specific services and pet access | P1 |
| FR-20 | Generate multilingual guides | P1 |
| FR-21 | Generate HTML previews from the same document model | P1 |
| FR-22 | Provide an interactive document editor | P2 |

The official Block 3 minimum requirements are full and personalized printable guides, a clear map of selected locations, schedules and access conditions, mandatory Social Services inclusion, a generation date, and generation from currently published information without further manual work. PDF is the preferred output format. Other priorities and technical decisions in this PRD are proposed implementation choices.

## 5. Architecture

```mermaid
flowchart TD
    A[Legacy Excel] --> C[Excel adapter]
    B[Future backend / frontend] --> D[JSON schema validation]
    C --> E[Canonical dataset]
    D --> E
    E --> F[Eligibility and filtering]
    F --> G[Document composition model]
    G --> H[Static map generation]
    G --> I[HTML / CSS layout]
    H --> I
    I --> J[PDF renderer]
    J --> K[Download / preview / print]
```

Separate input adapters, domain rules, map generation and document rendering. The rendering pipeline should be unaware of the original input source. Maintain a separate document composition model to enable future preview and editor functionality.

No resource database is required by the core service. The consuming system remains responsible for providing a current, authoritative snapshot of approved data.

## 6. Canonical data model

A resource represents a physical service location; each resource can provide multiple independently described services. Organizations operating at multiple addresses should have separate resource records, optionally linked by a shared organization ID.

### 6.1 Proposed schema

The following TypeScript interfaces describe the proposed JSON contract; the service may be implemented in any language.

```typescript
interface GuideDataset {
  schemaVersion: "1.0";
  language: string;
  sourceUpdatedAt?: string;
  resources: Resource[];
}

interface Resource {
  id: string;
  organizationId?: string;
  name: string;
  location: {
    address: string;
    district: string;
    latitude: number;
    longitude: number;
    directions?: string;
    googleMapsUrl?: string;
  };
  publicContact?: {
    phone?: string;
    email?: string;
    website?: string;
  };
  active: boolean;
  publicationStatus: PublicationStatus;
  services: Service[];
}

interface Service {
  id: string;
  category: ServiceCategory;
  types: string[];
  name?: string;
  schedule: string;
  accessConditions?: string;
  observations?: string;
  directAccess: boolean | null;
  active: boolean;
  publicationStatus: PublicationStatus;
  appointment?: {
    required: boolean | null;
    instructions?: string;
  };
  women?: {
    dedicatedService: boolean | null;
    details?: string;
    schedule?: string;
  };
  pets?: {
    allowed: boolean | null;
    details?: string;
    schedule?: string;
  };
}

type PublicationStatus = "draft" | "pending_review" | "published";

type ServiceCategory =
  | "social_services"
  | "sleep"
  | "day_rest"
  | "food"
  | "hygiene"
  | "employment"
  | "storage"
  | "advice"
  | "addiction_support"
  | "healthcare"
  | "other";
```

Schedules remain free-text strings in the MVP. Preserve approved wording, exceptions and access instructions. Structured opening hours for open/closed calculations are outside the scope of the PDF generator.

### 6.2 Service taxonomy

| Category ID | Meaning | Example service types |
| --- | --- | --- |
| `social_services` | Social Services | SIS, SAIER, CUESB |
| `sleep` | Overnight accommodation | Shelter |
| `day_rest` | Daytime rest | Day center |
| `food` | Food | Breakfast, lunch, dinner |
| `hygiene` | Personal hygiene | Shower, laundry, clothing, haircut |
| `employment` | Employment assistance | Training, job search |
| `storage` | Belongings storage | Luggage, correspondence |
| `advice` | Advice and guidance | Legal, administrative, social |
| `addiction_support` | Addiction services | Support, treatment |
| `healthcare` | Healthcare | Medical assistance |
| `other` | Other assistance | Additional approved services |

Category and service type are distinct: someone requesting showers should not automatically receive all hygiene services. If a legacy record bundles multiple services with different conditions, normalize them into independently filterable service records where the approved source supports this. Confirm exact identifiers and public-facing labels with Arrels.

## 7. Data normalization

### 7.1 Input adapters

- **Legacy Excel:** Upload the workbook, convert supported fields into canonical candidate records and return diagnostics. Approval is an external responsibility.
- **Canonical JSON:** Validate the incoming schema and business-rule prerequisites. Future backends transform their own records into this contract; they do not depend on the Excel adapter.

### 7.2 Legacy transformation rules

| Transformation | Example / behavior |
| --- | --- |
| Map legacy column names | `Nom de l'entitat` → `name` |
| Resolve alternative fields | Original and newer organization name columns |
| Extract coordinates | Coordinates in `Estat / Província` |
| Unflatten service groups | Service columns → individual service records |
| Normalize availability | `Sí, d'accés directe` → `directAccess: true` |
| Preserve uncertainty | Blank / unknown → `null`, not `false` |
| Normalize categories | `HIGIENE` → `hygiene` |
| Normalize types | `Dutxes` → `shower` |
| Resolve locations | Separate additional physical service locations |
| Strip private fields | Caller names, internal contacts and edit links |
| Detect conflicts | Historical duplicates, inconsistent access details |
| Resolve district | Verified coordinates + district boundaries, or approved district mapping |

Additional rules:

- Do not assume the newest submission is approved.
- Do not silently resolve contradictory access conditions or invent missing values.
- Validate coordinates. Google Maps viewport coordinates may not identify the actual resource location.
- Preserve submission IDs as strings; numeric Excel cells may already have lost precision.
- Do not expose internal contacts as public contact information without approval.
- Preserve approved descriptions and schedules; do not silently summarize or translate them.

### 7.3 Normalization output

The normalization endpoint returns candidate data plus field-level diagnostics. Unresolved candidates may be incomplete and must not be treated as render-ready until corrected and approved. The example below uses fictional row references.

```json
{
  "dataset": {
    "schemaVersion": "1.0",
    "language": "ca",
    "resources": []
  },
  "issues": [
    {
      "sourceRow": 12,
      "field": "location.district",
      "code": "DISTRICT_UNRESOLVED",
      "severity": "error"
    },
    {
      "sourceRow": 24,
      "field": "services.hygiene.directAccess",
      "code": "CONFLICTING_ACCESS_CONDITIONS",
      "severity": "error"
    }
  ]
}
```

### 7.4 Publication and trust boundary

| Input | Behavior |
| --- | --- |
| Raw historical Excel submissions | Normalize as candidates; do not automatically publish |
| Arrels-approved Excel-derived dataset | Eligible for generation |
| JSON from a trusted future backend | Render eligible approved records |
| Draft, pending-review, inactive or referral-only data | Exclude from public output |

The rendering service validates eligibility but does not independently verify real-world facts or grant publication approval. Publication flags are meaningful only when supplied by a trusted source. For operational use, Arrels must identify approved records and public fields through an approved export or external approval manifest. For the hackathon, use approved sample data or a clearly labeled demonstration fixture.

## 8. HTTP API specification

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/v1/normalize/excel` | Normalize legacy Excel and return diagnostics |
| POST | `/v1/guides/pdf` | Generate a printable PDF |
| POST | `/v1/guides/validate` | Validate a generation request without rendering |
| GET | `/health` | Health check |
| GET | `/docs` | Interactive OpenAPI documentation |

Only `POST /v1/guides/pdf` is necessary for normal integration with another team's backend.

### 8.1 Excel normalization

`POST /v1/normalize/excel` accepts `multipart/form-data` with an `.xlsx` file in the `file` field and returns JSON candidate records and diagnostics. Normalization is separate from generation and does not approve submissions.

### 8.2 PDF generation

```http
POST /v1/guides/pdf
Content-Type: application/json
```

```typescript
interface GenerateGuideRequest {
  dataset: GuideDataset;
  filters?: {
    categories?: ServiceCategory[];
    serviceTypes?: string[];
    districts?: string[];
  };
  options?: {
    language?: string;
    pageSize?: "A4";
    colorMode?: "color" | "monochrome";
  };
}
```

The language option selects an available approved language/template. It does not authorize automatic translation of resource facts. The MVP should support Spanish print labels and preserve approved source content, with the handling of Catalan source text confirmed by Arrels.

Successful response:

```http
HTTP/1.1 200 OK
Content-Type: application/pdf
Content-Disposition: attachment; filename="arrels-guide.pdf"
```

Response body: binary PDF.

Example consuming frontend:

```typescript
const response = await fetch(`${API_URL}/v1/guides/pdf`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(request),
});

if (!response.ok) {
  throw new Error(await response.text());
}

const pdf = await response.blob();
// Download, display in a PDF viewer, or open for printing.
```

### 8.3 Error handling

| Status | Meaning |
| --- | --- |
| 400 | Malformed request |
| 413 | Input exceeds configured size limit |
| 415 | Unsupported input format |
| 422 | Invalid data or missing generation prerequisites |
| 500 | Unexpected rendering failure |
| 503 | Required rendering dependency unavailable |

```json
{
  "error": {
    "code": "MISSING_SOCIAL_SERVICES",
    "message": "Approved Social Services information is required."
  }
}
```

Never return a silently incomplete document that appears valid. If a required map, mandatory Social Services information or other critical prerequisite cannot be supplied, fail with an actionable diagnostic.

## 9. Filtering and business rules

Implement the following as pure, independently testable domain logic, separate from the PDF renderer.

1. Only published, active resources and published, active, direct-access services may appear.
2. Evaluate filters at the service level, not merely at the resource level.
3. Multiple selected service values use OR; multiple selected districts use OR. Service and district criteria combine with AND. For the MVP, category and type selections are alternatives within the service criterion.
4. Omitted or empty filters mean no restriction for that dimension.
5. **Social Services are exempt from both service and district filters.** They remain subject to the public eligibility rules.
6. Include a resource if it has at least one eligible matching service; omit its unrelated services.
7. Multiple included services at one physical location share a map identifier.
8. With no matches, explicitly state that no matching services were found in the supplied published dataset, and still include Social Services.

Example (fictional data):

| Resource | District | Available services | Included for showers + storage in Ciutat Vella + Sant Martí |
| --- | --- | --- | --- |
| A | Ciutat Vella | Showers, food, storage | Showers, storage |
| B | Eixample | Showers, food | No |
| C | Sant Martí | Storage, showers | Storage, showers |
| D | Eixample | Social Services | Social Services |

### Integration prerequisite

The caller must provide the complete approved dataset, including mandatory Social Services records, or a pre-filtered approved selection that explicitly includes the complete mandatory Social Services block. A stateless renderer cannot retrieve records absent from the supplied snapshot. The expected mandatory set must be agreed with Arrels; checking only for one Social Services record would not prove completeness.

## 10. PDF design specification

### 10.1 Default template

**Format:** A4 portrait, dynamically paginated; suitable for a standard office printer. One excellent template is sufficient for the MVP.

Suggested composition:

```text
+--------------------------------------------------+
| ARRELS LOGO                 Date of generation   |
| Tu guía de recursos                              |
| Duchas y consigna · Ciutat Vella y Sant Martí     |
|                                                  |
|  GEOGRAPHICAL MAP WITH NUMBERED RESOURCE MARKERS  |
|  Legend, districts, roads, landmarks             |
|                                                  |
| DUCHAS                                           |
|  1. Resource name                                |
|     Address · schedule · access conditions       |
|                                                  |
| CONSIGNA                                         |
|  2. Resource name                                |
|     Address · schedule · access conditions       |
|                                                  |
| SERVICIOS SOCIALES                               |
|  Mandatory information (may continue on next page)|
|                                                  |
| #nadiedurmiendoenlacalle          Page X / Y      |
+--------------------------------------------------+
```

### 10.2 Document content

| Element | Requirement |
| --- | --- |
| Header | Arrels logo, title and generation date |
| Selection summary | Selected services and districts; indicate full guide where applicable |
| Map | Geographical locations, numbered markers and contextual landmarks |
| Legend | Clear marker/symbol explanation |
| Service sections | Group matching services by thematic category or type |
| Entries | Resource name, map identifier, address, schedule and access conditions |
| Relevant details | Approved appointment instructions, women-specific services, pet access and other important notes |
| Social Services | Always include mandatory information |
| Footer | Arrels slogan, page numbering and map attribution |

No recipient name or personal information should be included. The generation date is not a guarantee that every resource was re-verified on that date.

### 10.3 Layout and pagination

- Target one or two pages for small personalized selections where practical; allow larger selections and full guides to span additional pages.
- Keep resource entries together where possible and prevent orphaned section headers.
- Wrap long descriptions; never clip or truncate access conditions to fit a fixed page count.
- Avoid excessive font shrinking. Readability takes precedence over minimizing page count.
- Omit empty categories and keep identifiers consistent across all pages.

### 10.4 Accessibility and print

| Property | Proposed target |
| --- | --- |
| Body typography | 11–12 pt |
| Margins | At least 12 mm |
| Contrast | High-contrast text and markers |
| Color | No meaning conveyed exclusively by color |
| Icons | Supplement, never replace, understandable text |
| Grayscale | Fully legible in black-and-white printing |
| Text | Selectable PDF text and embedded fonts |
| Connectivity | No internet required to use the printed guide |
| Branding | Official Arrels colors, typefaces, logo and `#nadiedurmiendoenlacalle` |
| Ink consumption | Avoid unnecessary dark backgrounds and decorative photography |

Formal PDF/UA conformance is not an MVP claim unless the selected renderer supports it and it is tested.

## 11. Map generation

The map is a mandatory output, not an optional illustration. This is the primary rendering risk and should be investigated early.

### Requirements

- Calculate geographical bounds from included locations; provide enough surrounding context to navigate.
- Use accurate Barcelona geography, with roads, districts and useful landmarks.
- Display stable numbered markers matching resource entries.
- Handle nearby or overlapping markers without misleading positioning.
- Generate high-resolution or vector output suitable for print and monochrome use.
- Include required map attribution and ensure usage licenses permit the intended output.
- Every included physical location must be locatable on a map. If valid coordinates or a required map cannot be produced, report the issue rather than silently omit it.

A mandatory Social Services location outside the selected districts may force the map to zoom out. Consider a secondary map, overview or inset to preserve the usefulness of the main map while keeping all mandatory resources locatable.

### Implementation options

| Approach | Advantages | Trade-offs |
| --- | --- | --- |
| Static map image provider | Fast integration | Cost, licensing, external dependency |
| Headless browser map rendering | Flexible, familiar web tooling | Tile loading, browser startup and rendering complexity |
| Server-side vector rendering | High-quality output, precise control | Greater GIS implementation effort |
| Bundled Barcelona basemap | Predictable, inexpensive, potentially offline | Initial asset preparation, city-specific coverage |

**MVP preference:** A properly licensed reusable Barcelona basemap with dynamically plotted markers. Barcelona is the only supported city. Do not simply reuse the annual guide's map image, which already contains markers for the existing edition.

## 12. Technical architecture and non-functional requirements

### 12.1 Proposed implementation stack

| Layer | Technology |
| --- | --- |
| API | Python + FastAPI |
| Schema validation | Pydantic |
| Excel normalization | openpyxl |
| Geographical calculations | GeoJSON / Shapely or equivalent |
| Document templating | Jinja2 + HTML/CSS |
| PDF rendering | WeasyPrint or headless Chromium |
| Packaging | Docker |
| Documentation | OpenAPI / Swagger |
| Tests | pytest |

A TypeScript implementation is equally acceptable; integration contracts must remain independent of the implementation language. The renderer and map approach are subject to a feasibility test.

### 12.2 Suggested repository layout

```text
arrels-guide-api/
├── app/
│   ├── api/
│   │   ├── normalize.py
│   │   └── guides.py
│   ├── adapters/
│   │   └── legacy_excel.py
│   ├── models/
│   │   └── dataset.py
│   ├── domain/
│   │   ├── validation.py
│   │   └── filtering.py
│   ├── rendering/
│   │   ├── map.py
│   │   ├── document.py
│   │   └── pdf.py
│   └── templates/
│       ├── guide.html
│       └── print.css
├── assets/
│   ├── maps/
│   ├── branding/
│   └── fonts/
├── tests/
├── examples/
├── Dockerfile
└── README.md
```

### 12.3 Engineering targets

These targets are proposed, not commitments specified by Arrels or measured results.

| Requirement | Target |
| --- | --- |
| Personalized PDF latency | ≤5 seconds under normal conditions |
| Full guide latency | ≤15 seconds |
| Deployment | Single container |
| Database dependency | None |
| Paid API dependency | None for core functionality |
| Capacity | At least 40 resources and 76 services |
| Persistence | No source datasets or generated PDFs stored by default |
| Compatibility | Standard HTTP, JSON and PDF |
| Documentation | Install/run instructions, OpenAPI schema, examples and known limitations |
| Security | Schema validation, upload limits, rendering timeouts and HTML escaping |
| Privacy | No recipient personal data or unnecessary request logging |

Do not execute untrusted HTML or fetch arbitrary URLs supplied by callers. Protect Excel ingestion against oversized or malformed archives. Restrict access to normalization inputs and internal diagnostics; do not expose private workbook content through a public guide endpoint. Authorization of upstream resource management is outside the renderer's responsibility, but the deployment must establish a trusted publication boundary.

## 13. Future editor and extension points

Phase 2 may provide a standalone editor with a live preview of the same document composition model used by the PDF renderer. Potential controls include individual resource selection, language, compact/extended layouts, section order and print preview. Document configurations may later be saved as drafts.

Presentation edits must be distinct from changes to underlying resource facts. Opening hours, locations and access conditions must be updated and approved in the authoritative resource workflow. Draft/review/published statuses for resource data should not become a second source of truth inside the PDF service.

Potential future extensions include multilingual output, reliable translation of approved data, QR links to the current digital guide, and additional print formats.

## 14. Acceptance criteria

- [ ] **Legacy compatibility:** The supplied workbook can be imported into normalized candidates with explicit diagnostics. Any unsupported columns or categories are documented.
- [ ] **Backend compatibility:** An independent application can submit canonical JSON without using Excel.
- [ ] **Full guide:** An approved complete dataset produces a printable PDF.
- [ ] **Personalization:** Selecting showers and storage in two districts includes only matching services, plus mandatory Social Services.
- [ ] **Mandatory information:** Social Services remain included regardless of filters; missing mandatory input is reported.
- [ ] **Data integrity:** Draft, inactive, private, unverified-access and referral-only information is not published in the output.
- [ ] **Map integrity:** Each included physical location can be matched to its numbered map marker.
- [ ] **Pagination:** Long descriptions and larger datasets render without clipping or overlap.
- [ ] **Print accessibility:** Output remains understandable when printed in black and white.
- [ ] **Recency:** Output includes generation date and uses the supplied published snapshot.
- [ ] **Failure behavior:** Invalid requests and rendering failures produce clear machine-readable errors.
- [ ] **Portability:** Another team can run the service and generate a PDF from documented example requests.

## 15. Hackathon implementation plan

### Parallel workstreams

| Workstream | Responsibility | Deliverable |
| --- | --- | --- |
| Data | Schema and Excel normalization | Normalized candidate dataset and approved demo fixture |
| Cartography | Basemap and markers | Printable geographical map |
| Document | HTML/CSS and pagination | Accessible PDF template |
| API | Endpoints, filtering, integration and packaging | Working documented HTTP service |

Agree on the canonical contract and demonstration fixture before starting parallel work.

| Working time | Milestone |
| --- | --- |
| First 30 minutes | Agree on scope, contract, responsibilities and demo scenario |
| Next 90 minutes | Build independent modules and test map/PDF feasibility |
| Next 90 minutes | Integrate and generate first end-to-end PDF |
| Next 60 minutes | Test edge cases, map legibility and layout |
| Final 60 minutes | Package, document, demonstrate integration and rehearse |

If time is limited, prioritize the working canonical JSON → filtered PDF path, mandatory Social Services, accurate map and print quality. Narrow Excel category coverage if needed, and document unsupported fields explicitly. A bounded demonstration fixture is not a claim of production-ready import or publication eligibility.

### Demo scenario

1. Show a legacy Excel normalization response with explicit diagnostics.
2. Supply an approved demonstration dataset to the same PDF endpoint from an independent client.
3. Generate a full guide, then select showers and storage in Ciutat Vella and Sant Martí.
4. Show that unrelated services are excluded and Social Services are still included.
5. Download the generated PDF; demonstrate marker-to-entry correspondence, legible print layout and generation date.
6. Show the documented integration request and explain how other teams can consume the API.

## 16. Outstanding questions and dependencies

| Question | Why it matters |
| --- | --- |
| Which Excel records and services have been validated and approved? | Raw submissions cannot safely be published. |
| Is a separate cleaned, approved export available? | May substantially simplify normalization. |
| Which fields are public versus internal? | Prevent accidental disclosure. |
| Is there an authoritative coordinate/district dataset? | Ensure map and filter accuracy. |
| Is an unmarked, appropriately licensed Barcelona basemap available? | Reduce cartography risk. |
| Which general guidance sections from the annual guide must always appear? | Preserve essential orientation information. |
| What constitutes the complete mandatory Social Services block? | Enforce inclusion without relying on incomplete input. |
| Is one-sheet printing preferred, or are readable multi-page guides acceptable? | Confirm document layout priorities. |
| Can Arrels supply the official logo, fonts and brand guidelines? | Required for final visual identity. |
| Is Spanish sufficient, and how should approved Catalan data be handled? | Avoid inaccurate translation or mixed-language output. |

## 17. Definition of deliverable

The repository should contain:

- Working standalone PDF generation API.
- Documented, versioned canonical JSON schema.
- Legacy Excel adapter with diagnostics and documented coverage.
- Independently testable eligibility, filtering and composition logic.
- Dynamic geographical map generation.
- Accessible, branded print template.
- Example integration requests, approved or clearly labeled fictional fixtures, and generated PDFs.
- Automated tests for critical business rules.
- Deployment instructions, dependency/licensing information and known limitations.

**MVP focus:** one excellent document template, one canonical data model, two input formats and one reliable generation endpoint.

## 18. Product pitch

> An open-source, API-first document generation service that transforms validated social resource information into personalized, accessible, print-ready street guides. It works with Arrels' existing Excel-based workflow and integrates with any future backend, ensuring that people without internet access can benefit from the same up-to-date information as digital users.

## References and specification status

- `EN Hack-the-Map_Arrels-Challenge_Street-Guide_EN.pdf`: sections 01–02 (context and workflow), 03–04 (challenge and MVP), 05 (additional features), 06 (cross-cutting requirements), 07 (expected demonstration). Particularly pp. 6–8, 9–11.
- `BDD Recursos - Guia de carrer.xlsx`: current historical resource submissions, worksheet `Respostes Formulari`.
- `jotoform.html`: current information collection form and field definitions.
- `Guia de carrer_br.pdf`: 2026 annual print guide, directory and map.
- [Current digital guide](https://www.arrelsfundacio.org/es/guia-practica/).

This PRD is a Markdown consolidation of the proposed product specification. The canonical model, endpoints, stack, layout, priorities and performance targets are design proposals, not requirements explicitly prescribed by Arrels. The spreadsheet's approval status, public-field mapping, exact taxonomy, official brand assets and suitable basemap require confirmation. The proposed technology and performance targets have not yet been tested against the actual dataset.
