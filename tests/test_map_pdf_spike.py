"""Optional T006 checks; core service setup does not need the spike dependencies."""

import math

import pytest

pyproj = pytest.importorskip("pyproj")
fonttools = pytest.importorskip("fontTools.ttLib")

from experiments.map_pdf.run import ASSETS, map_svg, project, selected_resources, snapshot  # noqa: E402


def test_asset_integrity_and_real_geographical_context():
    data = snapshot()
    roads = [element for element in data["elements"] if element.get("tags", {}).get("highway")]
    assert len(roads) > 1000
    assert any(
        element.get("tags", {}).get("natural") == "coastline" for element in data["elements"]
    )
    assert any(
        element.get("tags", {}).get("name") == "Arc de Triomf" for element in data["elements"]
    )


def test_wgs84_projection_matches_independent_proj_for_all_fixture_locations():
    transform = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    for resource in selected_resources("full"):
        location = resource["location"]
        lon, lat = location["longitude"], location["latitude"]
        assert math.dist(project(lon, lat), transform.transform(lon, lat)) < 0.001


def test_clustered_markers_keep_distinct_badges_and_correct_geographical_anchors():
    resources = selected_resources("full")
    svg, report = map_svg(resources, snapshot(), True)
    markers = report["markers"]
    assert len(markers) == 40
    assert [marker["resourceId"] for marker in markers] == [
        resource["id"] for resource in resources
    ]
    assert len(report["controlPoints"]) >= 2
    assert "<svg " in svg and "<image " not in svg
    for i, marker in enumerate(markers):
        for j, other in enumerate(markers):
            if i == j:
                continue
            assert (
                math.hypot(marker["badgeX"] - other["badgeX"], marker["badgeY"] - other["badgeY"])
                > 46
            )
            assert (
                math.hypot(marker["badgeX"] - other["anchorX"], marker["badgeY"] - other["anchorY"])
                > 26
            )


def test_uncovered_geography_fails_instead_of_drawing_a_partial_map():
    resources = selected_resources("personalized")
    resources[0]["location"]["latitude"] = 42
    with pytest.raises(ValueError, match="exceed the prepared extract"):
        map_svg(resources, snapshot(), True)


def test_static_fonts_cover_source_accents_and_print_punctuation():
    for label in ("Regular", "Bold"):
        font = fonttools.TTFont(ASSETS / f"NotoSans-{label}.ttf")
        assert "fvar" not in font
        assert set(map(ord, "Àéíòïçñ¿¡·–")) <= set(font.getBestCmap())
