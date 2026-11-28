"""Printable-map completeness, independent positioning, collision safety and explicit failure."""

import math
import xml.etree.ElementTree as ET
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from pyproj import Transformer

from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.domain.composition import compose_guide
from app.domain.filtering import select_guide_data
from app.domain.validation import validate_generation_request
from app.geography.bundle import load_geography
from app.geography.coordinates import Bounds, GeographyError
from app.rendering import maps
from app.rendering.map_layout import MAX_CALLOUT, MAX_GROUND_SPAN_M, ground_scale, segment_distance
from app.rendering.maps import render_guide_maps
from scripts.demo_fixtures import load_catalog, load_request

SVG = "{http://www.w3.org/2000/svg}"


def document_for(scenario="personalized", color="monochrome"):
    raw = load_request(scenario)
    raw["options"] = {"colorMode": color}
    request = validate_generation_request(raw)
    return compose_guide(
        select_guide_data(request.dataset, request.filters, DEMO_MANDATORY_POLICY),
        request.filters,
        request.options,
        clock=lambda: datetime(2026, 11, 28, 12, tzinfo=UTC),
    )


@pytest.fixture(scope="module")
def full_atlas():
    return render_guide_maps(document_for("full"))


@pytest.mark.parametrize(
    "scenario",
    [
        case["id"]
        for case in load_catalog()["scenarios"]
        if case["expected"]["outcome"] == "selection"
    ],
)
def test_every_selected_location_has_one_numbered_detail_and_index_reference(scenario):
    document = document_for(scenario)
    original = document.model_dump_json()
    atlas = render_guide_maps(document)
    expected = {(item.resource_id, item.map_number) for item in document.locations}
    markers = [(p.id, m) for p in atlas.panels for m in p.markers]
    assert len(markers) == len(expected)
    assert {(m.resource_id, m.number) for _, m in markers} == expected
    assert {(ref.panel_id, ref.resource_id, ref.map_number) for ref in atlas.references} == {
        (panel_id, marker.resource_id, marker.number) for panel_id, marker in markers
    }
    assert [ref.map_number for ref in atlas.references] == sorted(number for _, number in expected)
    assert document.model_dump_json() == original
    for panel in atlas.panels:
        root = ET.fromstring(panel.svg)
        assert root.attrib["width"] == "180mm"
        assert not root.findall(f".//{SVG}image")
        assert not root.findall(f".//{SVG}script")
        svg_numbers = [
            int(group.attrib["data-map-number"])
            for group in root.findall(f".//{SVG}g")
            if "data-map-number" in group.attrib
        ]
        assert svg_numbers == [marker.number for marker in panel.markers]
        text = " ".join(root.itertext())
        for credit in atlas.attribution:
            assert " ".join(credit.split()) in " ".join(text.split())
        assert "N" in text and "límite de distrito" in text
        assert "aprox." in text


def test_positions_match_independent_projection_and_remain_within_the_bundled_map(full_atlas):
    transform = Transformer.from_crs(4326, 3857, always_xy=True)
    locations = {item.resource_id: item for item in document_for("full").locations}
    coverage = load_geography().coverage
    for panel in full_atlas.panels:
        view = panel.viewport
        assert coverage.covers_bounds(view.bounds)
        for marker in panel.markers:
            location = locations[marker.resource_id].location
            x, y = transform.transform(location.longitude, location.latitude)
            assert marker.anchor == pytest.approx(
                (
                    (x - view.left) / (view.right - view.left) * view.width,
                    (view.top - y) / (view.top - view.bottom) * view.height,
                ),
                abs=1e-7,
            )
            assert 0 < marker.anchor[0] < view.width and 0 < marker.anchor[1] < view.height


def test_callouts_remain_bounded_clear_of_badges_anchors_and_other_leaders(full_atlas):
    assert any(m.anchor != m.badge for p in full_atlas.panels for m in p.markers)
    for panel in full_atlas.panels:
        for marker in panel.markers:
            assert math.dist(marker.anchor, marker.badge) <= MAX_CALLOUT + 1e-7
            for other in panel.markers:
                if marker == other:
                    continue
                assert math.dist(marker.badge, other.badge) >= marker.radius + other.radius + 8
                assert math.dist(marker.badge, other.anchor) >= marker.radius + 8
                assert (
                    segment_distance(marker.badge, other.anchor, other.badge) >= marker.radius + 5
                )


def test_distant_mandatory_locations_have_detail_maps_and_readable_local_scale():
    atlas = render_guide_maps(document_for())
    assert atlas.panels[0].kind == "overview"
    assert len(atlas.panels) > 2
    by_resource = {ref.resource_id: ref.panel_id for ref in atlas.references}
    assert set(by_resource) == {"demo-a", "demo-c", "demo-sis", "demo-saier", "demo-cuesb"}
    assert by_resource["demo-cuesb"] != by_resource["demo-a"]
    for panel in atlas.panels[1:]:
        assert ground_scale(panel.viewport) * panel.viewport.width <= MAX_GROUND_SPAN_M
        assert panel.id in " ".join(ET.fromstring(atlas.panels[0].svg).itertext())


def test_adjacent_and_coincident_resources_keep_distinct_numbers_and_true_positions():
    document = document_for("full")
    location = next(item.location for item in document.locations if item.resource_id == "demo-a")
    crowded = tuple(
        item.model_copy(update={"location": location}) for item in document.locations[:16]
    )
    document = document.model_copy(update={"locations": crowded})
    atlas = render_guide_maps(document)
    assert len(atlas.references) == 16
    for panel in atlas.panels:
        if panel.markers:
            assert len({marker.anchor for marker in panel.markers}) == 1
            assert len({marker.badge for marker in panel.markers}) == len(panel.markers)
            if len(panel.markers) > 1:
                assert all(marker.anchor != marker.badge for marker in panel.markers)


def test_single_location_provides_context_without_an_unnecessary_overview():
    document = document_for()
    atlas = render_guide_maps(document.model_copy(update={"locations": document.locations[:1]}))
    assert len(atlas.panels) == len(atlas.references) == 1
    assert atlas.panels[0].kind == "detail"
    assert atlas.panels[0].markers[0].number == document.locations[0].map_number
    assert "Carrer" in atlas.panels[0].svg or "Avinguda" in atlas.panels[0].svg


@pytest.mark.parametrize("color", ["color", "monochrome"])
def test_rendering_is_deterministic_and_independent_of_input_location_order(color):
    document = document_for(color=color)
    first = render_guide_maps(document)
    reversed_document = document.model_copy(
        update={"locations": tuple(reversed(document.locations))}
    )
    assert render_guide_maps(reversed_document) == first
    if color == "monochrome":
        assert "#853a36" not in "".join(panel.svg for panel in first.panels)
    else:
        assert "#853a36" in "".join(panel.svg for panel in first.panels)


@pytest.mark.parametrize(
    "field,value,code",
    [
        ("latitude", float("nan"), "INVALID_COORDINATES"),
        ("longitude", "SECRET", "INVALID_COORDINATES"),
        ("latitude", 42, "MAP_OUTSIDE_COVERAGE"),
        ("longitude", 2.30, "OUTSIDE_BARCELONA"),
        ("district", "sants_montjuic", "DISTRICT_MISMATCH"),
    ],
)
def test_invalid_mandatory_location_fails_before_drawing_any_partial_map(
    monkeypatch, field, value, code
):
    document = document_for()
    # The first ID is mandatory in the personalized composition.
    index = next(i for i, item in enumerate(document.locations) if item.resource_id == "demo-cuesb")
    items = list(document.locations)
    items[index] = items[index].model_copy(
        update={"location": items[index].location.model_copy(update={field: value})}
    )
    document = document.model_copy(update={"locations": tuple(items)})

    def unexpected(*args):
        pytest.fail("No SVG may be drawn before all geography prerequisites pass")

    monkeypatch.setattr(maps, "_svg", unexpected)
    with pytest.raises(GeographyError) as caught:
        render_guide_maps(document)
    assert caught.value.issue.code == code
    assert caught.value.issue.field.startswith(f"/locations/{index}/location")
    assert "SECRET" not in str(caught.value)


@pytest.mark.parametrize("missing", ["basemap", "districts", "attribution"])
def test_missing_required_map_context_fails_explicitly(missing):
    bundle = replace(load_geography(), **{missing: ()})
    with pytest.raises(GeographyError) as caught:
        render_guide_maps(document_for(), geography=bundle)
    assert caught.value.issue.code == "GEOGRAPHY_ASSET_UNAVAILABLE"


def test_asset_loader_failure_reaches_caller_without_partial_output(monkeypatch):
    def unavailable():
        raise GeographyError("GEOGRAPHY_ASSET_UNAVAILABLE", "Restore bundled geography.")

    maps._default_cartography.cache_clear()
    monkeypatch.setattr(maps, "load_geography", unavailable)
    with pytest.raises(GeographyError) as caught:
        render_guide_maps(document_for())
    assert caught.value.issue.code == "GEOGRAPHY_ASSET_UNAVAILABLE"


def test_insufficient_context_coverage_is_not_silently_clipped():
    document = document_for()
    location = document.locations[0].location
    narrow = Bounds(
        location.longitude - 0.0001,
        location.latitude - 0.0001,
        location.longitude + 0.0001,
        location.latitude + 0.0001,
    )
    bundle = replace(load_geography(), coverage=narrow)
    with pytest.raises(GeographyError) as caught:
        render_guide_maps(
            document.model_copy(update={"locations": document.locations[:1]}), geography=bundle
        )
    assert caught.value.issue.code == "MAP_OUTSIDE_COVERAGE"


@pytest.mark.parametrize("invalid", ["empty", "duplicate-id", "duplicate-number"])
def test_invalid_internal_map_selection_is_explicit(invalid):
    document = document_for()
    items = list(document.locations)
    if invalid == "empty":
        items = []
    else:
        field = "resource_id" if invalid == "duplicate-id" else "map_number"
        items[1] = items[1].model_copy(update={field: getattr(items[0], field)})
    with pytest.raises(GeographyError) as caught:
        render_guide_maps(document.model_copy(update={"locations": tuple(items)}))
    assert caught.value.issue.code == (
        "EMPTY_MAP_SELECTION" if invalid == "empty" else "INVALID_MAP_SELECTION"
    )


def test_dynamic_labels_are_escaped_and_do_not_load_source_urls():
    document = document_for()
    item = document.locations[0].model_copy(
        update={"name": '<script src="https://example.org/private">&', "resource_id": "opaque<&id"}
    )
    atlas = render_guide_maps(document.model_copy(update={"locations": (item,)}))
    root = ET.fromstring(atlas.panels[0].svg)
    assert item.name in " ".join(root.itertext())
    assert not root.findall(f".//{SVG}script")
    assert not any(
        "href" in key or key.startswith("on") for node in root.iter() for key in node.attrib
    )
    assert "opaque<&id" not in atlas.panels[0].svg


def test_map_renderer_requires_the_public_composition_model():
    with pytest.raises(TypeError, match="composed GuideDocument"):
        render_guide_maps(load_request("personalized"))


def test_inline_panels_have_unique_ids_and_resolvable_local_clip_references(full_atlas):
    roots = [ET.fromstring(panel.svg) for panel in full_atlas.panels]
    ids = [node.attrib["id"] for root in roots for node in root.iter() if "id" in node.attrib]
    assert len(ids) == len(set(ids))
    for root in roots:
        for node in root.iter():
            if "clip-path" in node.attrib:
                target = node.attrib["clip-path"].removeprefix("url(#").removesuffix(")")
                assert target in ids


def test_unprintable_numbers_fail_explicitly_instead_of_clipping_a_badge():
    document = document_for()
    item = document.locations[0].model_copy(update={"map_number": 1234567})
    with pytest.raises(GeographyError) as caught:
        render_guide_maps(document.model_copy(update={"locations": (item,)}))
    assert caught.value.issue.code == "MAP_LAYOUT_UNAVAILABLE"
