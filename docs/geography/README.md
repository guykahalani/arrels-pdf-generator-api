# Offline Barcelona geography — T007

**Status:** Accepted on 2026-11-28 through your instruction to commit and push. No guide endpoint, eligibility/filtering rule, Excel adapter, or production document renderer was added by this task.

The packaged `barcelona-2026-11-28.1` bundle supplies ten official district polygons, twelve official label/control points, municipal outline, and 47,734 unmarked OSM features. The prepared map frame covers the complete city and surrounding context. Shapely 2.2.0 and pyproj 3.8.0 are pinned runtime dependencies; map lookup does not require a database, paid API, browser, or network service.

Review the [reference map](reference-map.png), [audit results](audit.json), and [asset provenance/licenses](../../app/geography/data/README.md). The preview shows district outlines/labels over real streets and coastline, with no resource markers. It is a verification image; final label placement, numbered service maps and inset layout remain T012 work.

## Coordinate conventions and source validation

Canonical locations use **latitude and longitude as separately named fields**. `Coordinates(latitude=..., longitude=...)` rejects strings, booleans, nonfinite numbers and values outside WGS84 bounds. Shapely/GeoJSON tuples use **x,y = longitude,latitude**. Transformer calls explicitly use `always_xy=True`, as described in [pyproj's documentation](https://pyproj4.github.io/pyproj/stable/api/transformer.html), to avoid a latitude/longitude axis swap.

Maps use EPSG:3857 with north increasing upwards; `Viewport.pixel` reverses only the output screen y axis. District lookup uses the original **EPSG:25831** geometry, so boundary distances are evaluated in local projected metres. The district assets are not simplified or independently reprojected into a different polygon topology. The official label points, provided in a separate source file, all fall inside their source districts and round-trip within 1 mm numerically. This establishes coordinate/mapping consistency, not 1 mm field accuracy or service-address verification.

All forty fictional locations in T005 match their intended district labels under this bundle; no fixture coordinates, labels or expected selections were changed. Their real-world service facts remain invented. Raw legacy coordinates and Maps viewport centers still need verification in the external workflow/T019; a range check or polygon hit does not verify an address.

## Use from domain/adapter/rendering code

```python
from app.geography.bundle import load_geography
from app.geography.coordinates import Coordinates, GeographyError, viewport_for

bundle = load_geography()  # Lazy, cached, immutable; no startup network or database.
point = Coordinates(latitude=41.38, longitude=2.173)  # Fictional fixture position.
result = bundle.resolve_district(point)
assert result.district == "ciutat_vella"

# Check a canonical label without treating it as approval to override a boundary.
bundle.validate_location(point, "ciutat_vella")
view = viewport_for([point], bundle.coverage, width=1400, height=1100)
x, y = view.pixel(point)
```

`DistrictResolution` returns the canonical ID, method (`coordinates` or `approved_mapping`), and ambiguity candidates when an approved mapping resolves one. An explicit mapping is an **internal trust decision**, supplied only from an externally approved mapping/manifest, not inferred from a caller's district string or exposed as a new generation request option:

```python
# Only after external approval of a boundary/overlap assignment:
result = bundle.resolve_district(point, approved_mapping="ciutat_vella")
```

This does not grant publication approval or verify the coordinates. An approved mapping must be consistent with a clear interior result or one of the boundary/overlap candidates; it cannot extend map coverage or assign an arbitrary nearest district. `validate_location` deliberately returns an ambiguity diagnostic at boundaries instead of treating its district argument as an approved override.

## Boundary and topology policy

- A point strictly inside one district and more than **0.5 m** from district boundaries resolves from coordinates.
- Points on edges/vertices, within the 0.5 m band (including just outside a ring), or in overlapping districts require an explicit approved mapping. The band is a numerical/source-edge policy, not a claim about GPS uncertainty. Points are never snapped or moved.
- Approved mappings may select only a candidate supported by that interior/boundary band; a contradictory mapping fails. Candidate ordering and ambiguity diagnostics are independent of polygon iteration order.
- Polygon holes and multipart districts are retained. Points outside all supplied districts are not assigned by distance. If the separate municipal outline covers a point but no district does, return `DISTRICT_UNRESOLVED` to expose the source gap.

The valid source district union differs from the valid municipal outline by about **1,681 m²** of symmetric difference over about **101.7 km²**. This includes differences on either side, not a single missing polygon. Small district overlaps also exist. These observations are recorded in the manifest; the implementation does not repair or force these source geometries into a perfect partition. Shapely's [boundary/containment predicates](https://shapely.readthedocs.io/en/stable/predicates.html) are used with the explicit metric band above.

## Coverage and safe diagnostics

Basemap context bounds are **west=1.97, south=41.28, east=2.31, north=41.51**. Context can show neighboring territory; that does not make its resources eligible as Barcelona locations. District resolution separately checks membership in the supplied city district geometry.

`viewport_for` fits included locations to an aspect-correct projected frame, adds context, and rejects any frame exceeding the prepared extract. Empty selections and invalid dimensions/padding also fail explicitly. One-point selections receive a nonzero minimum frame. A renderer must not silently crop out required locations or request missing map tiles after a coverage failure. Final alternative frames/insets remain T012.

`GeographyError.issue` is the existing safe `Diagnostic` model. Its field paths are relative to a canonical location and can be prefixed by the adapter/API for a particular resource. Messages do not echo raw coordinate values or source records.

| Code | Behavior |
| --- | --- |
| `INVALID_COORDINATES` | Reject unsupported numeric types, ranges, or nonfinite coordinates. |
| `UNPROJECTABLE_COORDINATES` | Latitude cannot be represented in the supported Web Mercator range. |
| `MAP_OUTSIDE_COVERAGE` | A point or its required surrounding frame exceeds bundled map coverage. |
| `OUTSIDE_BARCELONA` | No district geometry or boundary-band candidate covers the location. |
| `DISTRICT_UNRESOLVED` | Municipal geometry covers a point missing from the district layer; review source/mapping. |
| `DISTRICT_BOUNDARY_UNRESOLVED` | Boundary, vertex, near-boundary or overlap needs an approved assignment. |
| `DISTRICT_MISMATCH` | Supplied label/mapping contradicts the coordinate-supported district candidates. |
| `UNKNOWN_DISTRICT` | Unsupported canonical ID; no display-name alias guessing. |
| `EMPTY_MAP_SELECTION`, `INVALID_MAP_BOUNDS` | Map input/context cannot produce a valid frame. |
| `GEOGRAPHY_ASSET_UNAVAILABLE` | Required packaged data, integrity manifest, CRS, or geometry is missing/invalid. |

No HTTP mapping is installed by T007. Future integration should distinguish invalid input/prerequisites from unavailable required map assets; it must not produce a partial-looking successful PDF. Preserve the source credits in `bundle.attribution` whenever these layers appear in a map.

## Checks, preparation, and portability

```sh
python -m scripts.check_geography --output outputs/geography-audit
python -m pytest -W error
python -m ruff check .
python -m ruff format --check .
python -m pip check
python -m build --no-isolation
```

The audit checks the official controls and fictional coordinates, then writes a JSON report and SVG reference map. Fixture mismatches produce a nonzero exit after writing diagnostics; it never edits fixture positions automatically. The checked-in PNG was rasterized locally from that SVG for review, with browser networking disabled.

Tests cover official controls, all forty fixture positions, shared edges/vertices and the metric band, approved-mapping conflicts, holes/exclaves/overlaps/source gaps, reversed district order, invalid values, city-versus-basemap coverage, north-up map scaling, and damaged/incomplete assets. Source/wheel packaging is configured to include geometry, license texts, source manifest and notices; runtime loads them via `importlib.resources`, not repository-relative experiment paths. macOS arm64/Python 3.14 is the verified environment; Linux/container checks remain T025.

Verification passed with 88 tests, lint/format/dependency/schema checks, and byte-for-byte rebuilding of the generated bundle from the pinned local source files. A fresh environment installed the built wheel and only runtime dependencies outside the repository; district lookup, packaged credits, and the existing health/OpenAPI setup worked with `PROJ_NETWORK=OFF` and no Playwright or osmium installed.

The [asset guide](../../app/geography/data/README.md) documents offline rebuilding and explicit updates. Source preparation needs the optional `osmium` package from the spike environment, but an installed runtime wheel does not. The current City Council distribution metadata is dated 2021-12-01 and the OSM input 2026-11-21; this task does not claim those assets were surveyed or every resource reverified today. Arrels confirmation of operational coordinates and authoritative mapping remains T029.
