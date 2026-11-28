# Integrated maps and A4 pagination

T014 adds [`render_guide_html`](../../app/rendering/template.py), using the
composition model, explicit server branding, the shared T013 template, and T012
map rendering. It produces complete guide HTML for Chromium printing. It does
not own a browser lifecycle, timeouts, concurrency or temporary-file cleanup
(T015), and adds no HTTP endpoint (T016–T017).

T015's [bounded generation operation](generation.md) now supplies that isolated
browser lifecycle, including waiting for print readiness and cleaning up after
success, dependency failure or timeout.

```python
from app.rendering.template import DEMO_BRANDING, render_guide_html

# document comes from validation → mandatory policy/eligibility/selection
# → compose_guide. See composition.md for a complete fictional example.
html = render_guide_html(document, branding=DEMO_BRANDING)

# In the subsequent browser operation (illustrated by scripts.review_guide):
# page.emulate_media(media="print")
# page.set_content(html, wait_until="load")
# page.evaluate("window.arrelsPrintReady")  # MUST succeed before PDF export
# page.pdf(print_background=True, prefer_css_page_size=True)
```

The internal renderer accepts no caller-provided SVG, raw HTML, scripts, or
stylesheets. The map SVG and pagination script marked safe in the template come
only from controlled application code/assets. Source facts and branding text
remain escaped, including strings containing template syntax or `</script>`.

## Directory and maps

The directory appears first, beginning with Social Services, retaining the
composition's thematic order and every selected public detail. A navigation
note points to the map atlas at the end. Each resource heading links to its
detail panel (`Mapa D1`, etc.) and retains its composition number. The directory
and map locations must agree on resource ID, number, name and public location;
inconsistencies fail with a safe `GuideLayoutError.issue` diagnostic
(`DOCUMENT_MAP_MISMATCH`) before drawing maps. Normal geography failures also
propagate; there is no successful placeholder or omitted-location fallback.

Every atlas panel is printed once, on its own page, at **180 mm width**, with
its complete SVG legend and source credits. Maps are never reduced to fit a
header or cropped to force a short guide. Extra panels preserve readability
when mandatory locations are distant or markers crowd together. The full
directory and maps share one dynamic “Página X de Y” counter sequence.

The text-only `render_guide_template` remains available as a clearly marked
template review with an empty map slot. Integrated output removes those draft
labels. Demonstration branding and fictional-data notices remain explicit,
including a running notice on every page. Operational confirmation remains
T029–T030; map integration does not approve source data.

## Print preparation

- A4 portrait, 14 mm margins, **11.5 pt body text**. Map labels retain T012's
  physical sizes. Long text wraps without ellipses or font-size reduction.
- The packaged local `pagination.js` awaits the embedded fonts, then measures
  the actual 182 mm content width against the 269 mm printable page height.
- Resource entries that fit a page are kept together. Longer entries can split;
  a real table header repeats the resource number/name, thematic category and
  detail-map link on subsequent pages.
- Service/location rows and individual details stay together when they fit.
  Oversized rows and details can flow across pages. Service headings/types and
  thematic headings use break controls to stay with following content.
- An oversized map panel rejects `window.arrelsPrintReady` with
  `MAP_PRINT_OVERFLOW`; an impractically tall repeated resource header rejects
  with `PRINT_HEADER_TOO_TALL`. Neither triggers shrinking or truncation.
  Future orchestration must await this promise and map failures explicitly.
- Fonts, script, CSS and map geometry are local or embedded. No runtime tile,
  remote font or caller-link fetch is needed. URLs in public details remain
  printable text; directory-to-map navigation uses local document anchors.

This behavior is verified with the accepted T006 Chromium environment. Other
browsers and print engines are not substitutes for that verified renderer.
The output makes no formal PDF/UA conformance claim.

## Reproduction and checks

```sh
python -m scripts.review_guide
# Uses the existing optional T006 Playwright/pypdf tools and cached Chromium:
python -m scripts.review_guide --pdf
# Explicit oversized-layout failure probes; separate output keeps the matrix:
python -m scripts.review_guide --pdf --case no-matches --check-layout-failures \
  --output outputs/t014-layout-errors
```

HTML, PDF, first-screen PNG previews and JSON reports go to ignored
`outputs/t014-guide/`. The matrix covers both color modes for these fictional
cases. It leaves the accepted fixture files unchanged.

| Case | Locations | Map pages | Total pages per color mode |
| --- | ---: | ---: | ---: |
| Personalized, including distant mandatory locations | 5 | 5 | 9 |
| Full dataset | 40 | 8 | 50 |
| No ordinary matches, mandatory block only | 3 | 3 | 5 |
| Long paragraphs | 7 | 3 | 9 |
| Crowded, including coincident points | 40 | 8 | 50 |
| Long unbroken text stress input | 5 | 5 | 13 |

The twelve PDFs total 272 A4 pages. These are measured fixture results, not
fixed page-count guarantees. The full fixture repeats extensive fictional
warnings across 78 thematic entries and contains a long-text stress service;
resource grouping and complete wording take priority over a short guide.

Automated PDF review checks full source text across page breaks (ignoring only
known running/repeated headers), short-entry grouping, absence of orphaned
section/resource headings or empty pages, sequential page counts, all map
panels/marker text objects and last attribution lines, vector output, embedded
font streams/Unicode mappings, 180 mm map widths, and horizontal overflow.
Browser network access is disabled; attempted requests fail the review. Two
oversized-layout modes are separately checked to reject before PDF export.

The normal tests cover all successful selection fixtures, shared map numbers,
unique IDs, resolvable local links, content escaping, immutable inputs, map
dependency failures and inconsistent composition. Browser/PDF checks run via the
review script rather than starting a GUI process in ordinary pytest.

Verification passed with **376 tests** (15 focused integration checks), warnings
treated as errors, lint/format/dependency/schema checks and source/wheel builds.
The built wheel generated integrated HTML with maps, fonts and pagination assets
outside the checkout, offline and without optional browser/PDF/font imports.
The twelve PDF reviews and both explicit overflow failure modes passed; browser
network requests and horizontal overflow were absent. Short resources were
verified to remain on one page, and long paragraph/unbroken text remained complete
after removing only known running and repeated headers from extracted text.

## Manual review and physical print checklist

Digital review completed for the personalized guide, monochrome overview and
crowded radial map, long-paragraph continuation, and unbroken-text wrapping,
including rasterized PDF pages. Actual printer output remains for your review:

- [ ] Print a personalized guide in grayscale on A4 at 100% / actual size.
- [ ] Confirm the 14 mm margins and that footer page numbers remain printable.
- [ ] Read schedules, access conditions, small map labels and every source credit.
- [ ] Follow an entry's number and detail-map reference; find its exact position.
- [ ] Check shared/coincident dots and leader endpoints in the crowded example.
- [ ] Check the distant mandatory Social Services in the personalized guide.
- [ ] Print a long-text continuation and its final page; confirm the repeated
  resource context and final sentinel wording, with no cut text or orphan heading.
- [ ] Confirm all included pages retain the fictional-data warning and that the
  generation date is not presented as a service re-verification date.

Do not use these invented names/addresses to locate or recommend real services.
