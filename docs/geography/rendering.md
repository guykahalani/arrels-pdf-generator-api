# Printable guide maps

T012 adds [`render_guide_maps`](../../app/rendering/maps.py), consuming T011's
immutable `GuideDocument`. It returns SVG panels and an explicit resource/map
number → detail-panel index. It uses the [packaged geography](README.md), without
network requests, geocoding, external tiles, or source-specific fixture logic.

```python
from app.rendering.maps import render_guide_maps

# document comes from compose_guide after validation, mandatory policy,
# public eligibility, and selection. See ../contracts/composition.md.
atlas = render_guide_maps(document)
for panel in atlas.panels:
    print(panel.id, panel.kind, len(panel.markers))
    # Embed panel.svg directly in the eventual guide template.
for reference in atlas.references:
    print(reference.resource_id, reference.map_number, reference.panel_id)
```

## Layout and printing

- Preserve the **180 mm print width**, or enlarge it. Each SVG declares its
  physical dimensions and viewBox. Reducing it to a thumbnail loses the intended
  text size; the consuming guide template must allow extra maps/pages.
- Number text is about 11.2 pt; context labels are about 8.7–10.7 pt. The map is
  vector geometry, with Spanish instructions, original geographical names, roads,
  official district outlines/label points, available landmarks, north arrow,
  approximate ground-distance scale, and all required source credits.
- Nearby locations are grouped deterministically. Detail maps cover at most
  approximately 3.5 km ground width at their centre latitude, with at most twelve
  numbers. An overview appears when more than one detail map is needed.
- Overview rectangles/labels `Z1`, `Z2`, etc. identify zones. The printed index
  maps zones to detail panels `D1`, `D2`, etc., and panels to guide numbers.
  Nearby or coincident detail frames share a zone, so their overview labels do
  not stack. Plain dots show geographical positions; individual guide numbers
  appear on the detail maps.
- Composition numbers are preserved, including distinct resources at identical
  coordinates. They are never regenerated, merged by proximity, or dropped.
- A number badge can move at most 25.2 mm from its true dot, joined by a leader.
  Badges do not cover other badges or location dots. Leaders avoid other badges
  and crossings outside a 2.16 mm cluster of starting dots. Dense shared points
  use radial callouts; unresolved layouts receive additional detail maps.
- Color and monochrome modes use the same geometry and numbering. Explanations,
  numbers, line styles and symbols carry meaning independently of color.

The returned objects are frozen dataclasses; inputs are not mutated. Only
geography and its spatial index are cached, not caller data or rendered maps.
SVGs contain no scripts, external images, links, or font loading. The consuming
template must supply its licensed fonts; the review harness uses the existing
T006 Noto Sans assets. Clip-path/title IDs are unique within one atlas; embed one
copy of each panel per document.

## Explicit prerequisites and errors

All locations are validated **before any SVG is drawn**, including mandatory
Social Services outside selected districts. Coordinates must be finite, covered
by the map bundle, and consistent with the official district lookup. Boundary
ambiguities retain T007's explicit behavior; a canonical district label does not
authorize guessing a boundary assignment.

`GeographyError.issue` supplies safe codes and paths. Location failures are
prefixed with `/locations/{index}` in the composition model. They do not echo
rejected values. Existing geography failures include `INVALID_COORDINATES`,
`MAP_OUTSIDE_COVERAGE`, `OUTSIDE_BARCELONA`, `DISTRICT_MISMATCH`,
`DISTRICT_BOUNDARY_UNRESOLVED`, and `GEOGRAPHY_ASSET_UNAVAILABLE`.

Additional map prerequisites are `EMPTY_MAP_SELECTION`, `INVALID_MAP_SELECTION`
(duplicate resource IDs/numbers), and `MAP_LAYOUT_UNAVAILABLE` (no printable
callout/layout). Context bounds must also fit the prepared extract: cropping
away a location or using unavailable map context is not an acceptable fallback.
The operation returns a complete atlas or raises, never a partial success.
HTTP/application-error mapping remains T015–T017.

## Reproduce and review

With the ordinary development environment:

```sh
python -m scripts.review_maps
python -m pytest tests/test_maps.py -W error
```

This writes SVG panels and `report.json` into ignored `outputs/t012-maps/`.
To create A4 **map-only review sheets**, use the already documented
[T006 optional environment/browser](../../experiments/map_pdf/README.md):

```sh
python -m scripts.review_maps --pdf
```

The harness supplies licensed fonts, disables browser network access, checks
actual text bounding boxes, A4 page counts, selectable numbers, embedded fonts
(including Chromium's Type3 glyph programs for text halos), and absence of
raster images. It also writes PNG browser previews of each case's first two
panels. macOS browser startup may require execution outside the agent sandbox.
These checks do not install an application PDF pipeline or HTTP endpoint.

| Fictional review case | Locations | Overview + detail sheets |
| --- | ---: | ---: |
| Personalized, including distant mandatory locations | 5 | 1 + 4 |
| Full dataset | 40 | 1 + 7 |
| No ordinary matches; mandatory services only | 3 | 1 + 2 |
| Crowded stress input, including twelve coincident locations | 40 | 1 + 7 |

Each case is rendered in color and monochrome. The crowded request is assembled
in memory from invented records; the accepted fixture files are unchanged.
Automated checks additionally cover every successful fixture scenario,
independent coordinate projection, single-location context, deterministic order,
coincident identities, marker clearances, source-label escaping, and explicit
invalid-location/missing-asset failures before rendering.

Verification passed with **347 tests** (31 focused map checks), warnings treated
as errors, lint/format/dependency/schema checks, and source/wheel builds. All
eight review PDFs total 48 A4 sheets, with zero browser network requests or
clipped labels and only embedded Noto Sans Regular/Bold fonts. The full
40-location atlas was also generated offline directly from the built wheel in
an isolated Python invocation outside the checkout, without importing optional
browser/PDF/font tooling or repository scripts.

Visual review of the generated monochrome overview, personalized detail and
crowded radial callouts is recorded for T012. Physical printer review remains
for the integrated guide in T014: print at 100% size, check road/number legibility
and leader endpoints, confirm every number against the directory, and inspect
nearby and distant mandatory locations. Extra detail sheets intentionally take
priority over forcing a small page count. Complete-guide composition and
pagination are separate from these map-only sheets.

Source timestamps and generation date do not verify real-world positions or
service availability. All review records are fictional. Production geography,
publication and branding confirmations remain T029–T030.

T014's [integrated print layout](../contracts/print-layout.md) embeds these
panels at their full 180 mm width, adds directory references and shared page
numbering, and records the complete-guide print review checklist.
