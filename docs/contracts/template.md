# A4 guide template

T013 adds [`render_guide_template`](../../app/rendering/template.py), using the
immutable T011 `GuideDocument` and an explicit server-side `GuideBranding`.
The packaged Jinja2 template autoescapes all source facts and branding text.
It is independent of FastAPI, Excel, geographical rendering and Chromium.

```python
from app.rendering.template import DEMO_BRANDING, render_guide_template

# Compose after mandatory validation, eligibility and selection;
# see composition.md for the complete fictional request example.
html = render_guide_template(document, branding=DEMO_BRANDING)
```

The result is a **template review**, with a conspicuous map placeholder and draft
footer. It must not be presented as a finished printable guide. T014 integrates
the T012 maps, their references and credits, and checks complete-guide pagination
and print quality. T015 adds the bounded generation pipeline; T017 adds downloads.
This function does not expose a public HTML preview endpoint (P1/T036).

T014's separate [`render_guide_html`](print-layout.md) now integrates the map
atlas, resource-to-map links and measured print preparation. The text-only
template review described here retains its marked empty slot.

## Content and presentation

- Spanish print labels, title, generation date, full/personalized selection
  summary, no-match notice when present, and thematic sections in composition
  order, including the mandatory Social Services block.
- Resource name and shared map number, address, readable district, directions,
  location URL and supplied public contacts. Contact and location URLs are
  printable plain text, not assets to fetch.
- Every selected service name/type, schedule, access condition, appointment
  requirement/instructions, women-specific details/schedule, pet details/schedule
  and observations. Optional absent details are omitted. Explicit unknown flags
  read “No consta”, separately from “No” and “Sí”; no access facts are invented.
- Original source text remains unmodified and escaped, including Catalan,
  punctuation, line breaks and long paragraphs. Spanish labels do not authorize
  translation. Source spans declare the supplied content language.
- A4 portrait, 14 mm margins, 11.5 pt body text, 12 pt entry headings and high
  contrast. Long text wraps without clipping, ellipses, fixed entry heights or
  font shrinking. Initial heading-break rules are present; robust grouping,
  dynamic page numbers and complete print acceptance remain T014.
- Semantic headings, articles, description lists, accessible numeric marker
  labels, generation `<time>`, slogan and a footer explaining that generation
  does not imply re-verification. No recipient fields are accepted or rendered.

`GuideBranding` configures the name/text wordmark, title, slogan, six-digit hex
accent color and explicit demonstration mode. Color mode uses that accent;
monochrome uses black. Numbers, labels and borders carry meaning without color.
Branding comes from trusted server configuration, not the generation request.
Setting `demonstration=False` is not evidence of production approval.

`DEMO_BRANDING` uses a clearly labeled text placeholder, not an official logo,
plus a prominent fictional-data warning and a repeated warning in every printed
page's margin. Official assets and brand/content permissions remain T029–T030.
No general guidance is invented. Maps and their attribution are not inserted
until T014; the empty slot explicitly says “MAPA PENDIENTE”.

## Assets and dependencies

The package includes the HTML/CSS, licensed Noto Sans Regular/Bold static fonts,
OFL license and pinned font source metadata. See the
[asset notices](../../app/rendering/assets/README.md). Font bytes are copied from
the accepted T006 assets and embedded as data URLs. Rendering works from an
installed wheel without the experiment directory or fontTools. It uses Jinja2
3.1.6 and its resolved MarkupSafe 3.0.4 dependency, recorded in all lock snapshots.

Only bundled CSS/font declarations use Jinja's `safe` filter. Source strings
never become template code or HTML. Accent colors cannot introduce CSS, and no
caller-controlled logo URLs, raw HTML, map SVG or stylesheets are accepted.
Missing template/font files fail rather than silently using an incomplete
template. Later orchestration owns application-error mapping and asset policy.

## Review

```sh
python -m scripts.review_template
python -m pytest tests/test_template.py -W error
# Optional: the T006 browser/PDF environment and cached Chromium are required.
python -m scripts.review_template --pdf
```

Outputs are ignored local files under `outputs/t013-template/`. Four fictional
cases (personalized, full, mandatory-only/no-match and long-content) are generated
in both color modes. The PDF harness checks A4, all source text including long
paragraphs, embedded font streams/Unicode mapping, horizontal overflow, and a
fictional-data notice on every page. Browser network access is disabled and
attempts are rejected and reported. It creates HTML, PDF, screen PNG previews and
a JSON report; the PDF export is a review harness, not the production pipeline.
macOS browser startup may require execution outside the agent sandbox.

The full fixture deliberately contains long and repeated fictional warnings;
draft page counts are not final guide page-count targets. Physical print review,
map correspondence, page counters and final grouping/pagination remain T014.
There is no claim of formal PDF/UA conformance or real-data approval.

Verification passed with **361 tests**, including 14 focused template checks,
warnings treated as errors, lint/format/dependency/schema checks and source/wheel
builds. The built wheel renders the template and embedded fonts outside the
checkout without optional browser/PDF/font tools. Copied fonts and license/source
files match the accepted T006 files byte-for-byte. Eight review PDFs total 80
A4 pages: personalized 4, full 29, no-match 2 and long-content 5 pages per color
mode. All source details survive PDF extraction, fonts are embedded, horizontal
overflow and network requests are absent, and every page has its demonstration
warning. The personalized monochrome preview was visually inspected.
