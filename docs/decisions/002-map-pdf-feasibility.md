# Map/PDF feasibility decision

- **Task:** T006
- **Date:** 2026-11-28
- **Status:** Accepted on 2026-11-28 through your instruction to commit and push; production limitations remain unresolved.
- **Scope:** [T001 baseline](001-mvp-architecture-and-contract.md), PRD §§10–12, and the [T005 fictional fixtures](../../examples/fixtures/demo-v1/README.md).

Use **headless Chromium through Playwright**, a **bundled OpenStreetMap vector extract**, and **static Noto Sans fonts** as the implementation baseline for subsequent map/document tasks. The experiment produced actual A4 PDFs with geographically projected streets/landmarks and numbered fictional locations. The result supports proceeding to production module work; it does not deliver those modules or resolve Arrels' production dependencies.

## Evidence

Run on macOS arm64, Python 3.14.7, Playwright 1.65.2 / Chromium 159.0.8154.6. Exact versions, machine platform, marker coordinates, source fingerprints, and checks are recorded in the [report](../../experiments/map_pdf/samples/report.json) and [source manifest](../../experiments/map_pdf/assets/sources.json).

| Sample | Locations / services | Pages | Generation with an already launched browser |
| --- | --- | --- | --- |
| [Personalized color](../../experiments/map_pdf/samples/personalized-color.pdf) | 5 / 7 | 3 | 0.6010 s |
| [Personalized monochrome](../../experiments/map_pdf/samples/personalized-monochrome.pdf) | 5 / 7 | 3 | 0.5802 s |
| [Full monochrome](../../experiments/map_pdf/samples/full-monochrome.pdf) | 40 / 78 | 14 | 0.6041 s |

Browser startup measured separately: **0.0658 s**. Each generation measurement includes fixture materialization/schema validation, oracle selection, map construction, HTML/font setup, and PDF generation. It excludes downloads, extract preparation, initial asset loading, PDF inspection, and preview rasterization. These are single-machine feasibility observations, not percentile benchmarks or production latency guarantees. T026 still owns cold/warm/concurrency/capacity measurements in the packaged runtime.

Verified in the generated files: A4 page boxes; embedded Noto Sans Regular/Bold font streams; Unicode mappings and selectable text; all selected schedules/conditions/observations including the long-text ending; and zero raster image objects on map pages. The full fixture spans 14 pages without losing text. The repeated fictional notices inflate these samples; a final compact template has not been tested.

The map uses 19,816 retained real OSM features, including street geometry, parks, coastline, and named reference features. Streets, markers, and reference coordinates share the same transform. Independent PROJ comparison differed by less than 0.001 m (the recorded maximum is below 3×10⁻⁹ m). That measures mathematical consistency only; it does not certify service coordinates, district assignments, or OSM positional accuracy. Way-based reference anchors use their bounding-box centers; node anchors use stored coordinates.

PDFKit previews of the map pages and directory pages were visually inspected. The full map's 40 numbered badges are distinct; displaced badges have leader lines to their original coordinates. The [monochrome map preview](../../experiments/map_pdf/samples/full-monochrome-page-1.png) shows the actual PDF, not a substitute map screenshot. The personalized monochrome PDF preview has equal red/green/blue channels throughout, and meaning is carried by numbers/text/lines. Physical office-printer output still needs your review and T014/T028 checks.

## Renderer and font findings

WeasyPrint 70.0 installed as a Python package but its diagnostic command failed because native GObject/Pango dependencies are missing. No system packages were installed. This matches its [documented installation requirements](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html). It remains a possible alternative in a properly configured environment, but it has not rendered this dataset here.

Chromium's [print-to-PDF interface](https://playwright.dev/python/docs/api/class-page#page-pdf) passed with local assets and print CSS. The first variable-font output used Type 3 glyph programs. Static regular/bold instances plus plain SVG text and a vector north arrow produced conventional embedded font streams and removed system-font fallback. The experiment's font inspection rejects missing font streams or Unicode mappings rather than merely checking appearance.

Noto Sans is a demonstration font, not an official branding decision. Its pinned source and the static-instance modification are documented with the supplied [SIL OFL text](../../experiments/map_pdf/assets/NotoSans-OFL.txt). The source license permits bundling and embedding subject to its conditions; final Arrels fonts/permissions remain T029.

## Basemap and licensing finding

The [BBBike Barcelona PBF](https://download.bbbike.org/osm/bbbike/Barcelona/) supplied a working downloadable extract after public Overpass requests failed. Its header timestamp is 2026-11-21, and the provider checksum matched. Only the small clipped/reduced database and reproduction script are included in the repository; the approximately 70 MB upstream file is not.

The derived map data is distributed under **ODbL 1.0**, with its source/procedure, license copy, attribution, and hashes retained. PDFs print the OSM contributor credit and the full copyright URL beside the map, following the [OSM copyright guidance](https://www.openstreetmap.org/copyright). Fonts are supplied separately under OFL. This is a feasible print/offline licensing path; it is not permission to use unrelated tiles or the already-marked annual-guide map. See the [asset notices](../../experiments/map_pdf/assets/README.md) for the precise files and transformations.

Asset preparation is a deliberate development step. Rendering uses the cached snapshot/font bytes with browser networking disabled; the final run attempted **zero** external requests. Public Overpass instances are unsuitable as a required rendering backend; their [operator guidance](https://dev.overpass-api.de/overpass-doc/en/preface/commons.html) also discourages depending on them that way. No paid API is needed by the demonstrated path.

## Limits and next tasks

- **T007:** Promote the prototype extract approach into versioned production geography. Add verified district boundaries/labels, coverage/update policy, improved road/landmark label placement, and authoritative district lookup. This prototype has no administrative boundaries and does not resolve the fictional fixtures' district accuracy. Sparse local street labels and potential landmark/road label conflicts need cartographic work.
- **T011–T012:** Implement the independent composition model, physical-location identity, stable numbering, and robust map layouts/insets. This experiment reads T005's expected selections and uses sorted resource IDs; it does not implement filtering or mandatory policy.
- **T013–T014:** Build the actual Spanish branded template, practical detail labels, pagination, repeated section context, and small-selection layout. A resource/service can continue on another page in this prototype; complete orphan control is not proven. The directory currently shows transport category/type identifiers. The sample clock is fixed for reproducibility. No formal PDF/UA claim is made.
- **T015/T023/T025/T026:** Establish browser lifecycle/timeouts/concurrency, controlled asset access, process isolation, Linux system dependencies and container packaging, then benchmark it. The prototype uses trusted local fictional inputs only and is not a hardened production renderer.
- **T029/T030:** Confirm actual public data, the complete mandatory block, brand assets and wording, and authoritative coordinates. Passing this experiment grants no publication approval.

Reproduction commands and optional dependency installation are in the [experiment guide](../../experiments/map_pdf/README.md). T006 is done; no other task was picked up and no API endpoint was added.
