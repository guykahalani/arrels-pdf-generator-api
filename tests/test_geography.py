"""Source-backed control points, explicit ambiguity, coverage, and installed asset contracts."""

import json
import math
from dataclasses import replace
from importlib.resources import files

import pytest
from shapely.geometry import MultiPolygon, Polygon, box

from app.geography.bundle import DistrictGeometry, _load_bundle, load_geography
from app.geography.coordinates import LOCAL_TO_WGS, Coordinates, GeographyError, viewport_for
from scripts.demo_fixtures import load_request


def point(x, y):
    lon, lat = LOCAL_TO_WGS.transform(x, y)
    return Coordinates(lat, lon)


@pytest.fixture
def synthetic():
    bundle = load_geography()
    west = box(430000, 4583000, 431000, 4584000)
    east = box(431000, 4583000, 432000, 4584000)
    return replace(
        bundle,
        municipality=box(430000, 4583000, 432000, 4584000),
        districts=(
            DistrictGeometry("eixample", "02", "Synthetic west", west, ()),
            DistrictGeometry("gracia", "06", "Synthetic east", east, ()),
        ),
        basemap=(),
    )


def test_all_official_label_controls_resolve_and_roundtrip_in_declared_axis_order():
    bundle = load_geography()
    controls = json.loads(files("app.geography").joinpath("data/control-points.json").read_text())[
        "controls"
    ]
    assert len(controls) == 12
    for control in controls:
        coordinate = Coordinates(control["latitude"], control["longitude"])
        assert bundle.resolve_district(coordinate).district == control["district"]
        assert math.dist(coordinate.local(), control["nativeEastingNorthing"]) < 0.001
    assert len({control["district"] for control in controls}) == 10


def test_fictional_locations_now_match_official_district_geometry():
    bundle = load_geography()
    for resource in load_request("full")["dataset"]["resources"]:
        location = resource["location"]
        assert (
            bundle.validate_location(
                Coordinates(location["latitude"], location["longitude"]), location["district"]
            ).district
            == location["district"]
        )


def test_interior_mapping_and_mismatch_are_explicit(synthetic):
    coordinate = point(430500, 4583500)
    assert synthetic.resolve_district(coordinate).district == "eixample"
    assert (
        synthetic.resolve_district(coordinate, approved_mapping="eixample").method
        == "approved_mapping"
    )
    with pytest.raises(GeographyError) as caught:
        synthetic.resolve_district(coordinate, approved_mapping="gracia")
    assert caught.value.issue.code == "DISTRICT_MISMATCH"
    with pytest.raises(GeographyError) as caught:
        synthetic.validate_location(coordinate, "gracia")
    assert caught.value.issue.code == "DISTRICT_MISMATCH"


@pytest.mark.parametrize("offset", [0, -0.25, 0.25])
def test_shared_or_near_boundaries_require_external_mapping(synthetic, offset):
    coordinate = point(431000 + offset, 4583500)
    with pytest.raises(GeographyError) as caught:
        synthetic.resolve_district(coordinate)
    assert caught.value.issue.code == "DISTRICT_BOUNDARY_UNRESOLVED"
    for district in ("eixample", "gracia"):
        assert (
            synthetic.resolve_district(coordinate, approved_mapping=district).district == district
        )


def test_outer_vertex_and_boundary_band_are_not_guessed(synthetic):
    for coordinate in (
        point(430000, 4583000),
        point(430000.25, 4583500),
        point(429999.75, 4583500),
    ):
        with pytest.raises(GeographyError) as caught:
            synthetic.resolve_district(coordinate)
        assert caught.value.issue.code == "DISTRICT_BOUNDARY_UNRESOLVED"
        assert (
            synthetic.resolve_district(coordinate, approved_mapping="eixample").district
            == "eixample"
        )
    assert synthetic.resolve_district(point(430001, 4583500)).district == "eixample"


def test_holes_exclaves_overlaps_and_source_gaps_have_explicit_behavior(synthetic):
    shell = [(430000, 4583000), (431000, 4583000), (431000, 4584000), (430000, 4584000)]
    hole = [(430400, 4583400), (430600, 4583400), (430600, 4583600), (430400, 4583600)]
    district = replace(synthetic.districts[0], geometry=Polygon(shell, [hole]))
    holed = replace(synthetic, districts=(district,), municipality=None)
    with pytest.raises(GeographyError) as caught:
        holed.resolve_district(point(430500, 4583500))
    assert caught.value.issue.code == "OUTSIDE_BARCELONA"
    gap = replace(holed, municipality=synthetic.municipality)
    with pytest.raises(GeographyError) as caught:
        gap.resolve_district(point(430500, 4583500))
    assert caught.value.issue.code == "DISTRICT_UNRESOLVED"
    islands = MultiPolygon(
        [box(430000, 4583000, 430200, 4583200), box(430800, 4583800, 431000, 4584000)]
    )
    island_bundle = replace(synthetic, districts=(replace(district, geometry=islands),))
    assert island_bundle.resolve_district(point(430900, 4583900)).district == "eixample"
    overlap = replace(
        synthetic,
        districts=tuple(
            replace(d, geometry=box(430000, 4583000, 431000, 4584000)) for d in synthetic.districts
        ),
    )
    with pytest.raises(GeographyError) as caught:
        overlap.resolve_district(point(430500, 4583500))
    assert caught.value.issue.code == "DISTRICT_BOUNDARY_UNRESOLVED"


def test_real_shared_boundary_does_not_depend_on_polygon_iteration_order():
    bundle = load_geography()
    a, b = bundle.districts[:2]
    shared = a.geometry.boundary.intersection(b.geometry.boundary)
    assert shared.length > 100
    p = shared.interpolate(shared.length / 2)
    with pytest.raises(GeographyError) as caught:
        bundle.resolve_district(point(p.x, p.y))
    assert caught.value.issue.code == "DISTRICT_BOUNDARY_UNRESOLVED"
    assert bundle.resolve_district(point(p.x, p.y), approved_mapping=a.id).district == a.id
    reversed_bundle = replace(bundle, districts=tuple(reversed(bundle.districts)))
    with pytest.raises(GeographyError) as reversed_error:
        reversed_bundle.resolve_district(point(p.x, p.y))
    assert reversed_error.value.issue.model_dump() == caught.value.issue.model_dump()


@pytest.mark.parametrize(
    ("lat", "lon"),
    [
        (True, 2.17),
        (41.38, "2.17"),
        (float("nan"), 2.17),
        (41.38, float("inf")),
        (91, 2.17),
        (41.38, -181),
    ],
)
def test_invalid_coordinates_fail_without_coercion_or_echo(lat, lon):
    with pytest.raises(GeographyError) as caught:
        Coordinates(lat, lon)
    assert caught.value.issue.code == "INVALID_COORDINATES"
    assert caught.value.issue.field in ("/location/latitude", "/location/longitude")


def test_outside_city_and_outside_extract_are_distinct():
    bundle = load_geography()
    for coordinate, expected in [
        (Coordinates(41.4, 2.30), "OUTSIDE_BARCELONA"),
        (Coordinates(42, 2.17), "MAP_OUTSIDE_COVERAGE"),
    ]:
        with pytest.raises(GeographyError) as caught:
            bundle.resolve_district(coordinate)
        assert caught.value.issue.code == expected
    with pytest.raises(GeographyError):
        Coordinates(90, 0).web_mercator()


def test_viewport_preserves_north_up_scale_and_complete_city_context():
    bundle = load_geography()
    south, north = Coordinates(41.316, 2.0517), Coordinates(41.469, 2.23)
    view = viewport_for([south, north], bundle.coverage)
    assert bundle.coverage.covers_bounds(view.bounds)
    assert view.pixel(north)[1] < view.pixel(south)[1]
    assert view.pixel(north)[0] > view.pixel(south)[0]
    single = viewport_for([Coordinates(41.39, 2.17)], bundle.coverage)
    x, y = single.pixel(Coordinates(41.39, 2.17))
    assert x == pytest.approx(single.width / 2) and y == pytest.approx(single.height / 2)
    with pytest.raises(GeographyError):
        viewport_for([], bundle.coverage)
    with pytest.raises(GeographyError):
        viewport_for([Coordinates(bundle.coverage.south, bundle.coverage.west)], bundle.coverage)


def test_asset_corruption_and_incomplete_manifest_fail_actionably(tmp_path):
    source = files("app.geography").joinpath("data")
    for name in (
        "manifest.json",
        "districts.json",
        "control-points.json",
        "basemap.geojson.gz",
        "CC-BY-4.0.txt",
        "ODbL-1.0.txt",
    ):
        (tmp_path / name).write_bytes(source.joinpath(name).read_bytes())
    original = (tmp_path / "districts.json").read_bytes()
    (tmp_path / "districts.json").write_text("{}")
    with pytest.raises(GeographyError) as caught:
        _load_bundle(tmp_path)
    assert caught.value.issue.code == "GEOGRAPHY_ASSET_UNAVAILABLE"
    (tmp_path / "districts.json").write_bytes(original)
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    manifest["sha256"].pop("districts.json")
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(GeographyError):
        _load_bundle(tmp_path)
