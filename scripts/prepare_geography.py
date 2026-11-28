"""Prepare versioned offline geography from explicit local public-source downloads."""

import argparse
import gzip
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "app/geography/data"
COVERAGE = [1.97, 41.28, 2.31, 41.51]  # west, south, east, north; context around all city districts
IDS = [
    "ciutat_vella",
    "eixample",
    "sants_montjuic",
    "les_corts",
    "sarria_sant_gervasi",
    "gracia",
    "horta_guinardo",
    "nou_barris",
    "sant_andreu",
    "sant_marti",
]
ADMIN_URL = (
    "https://opendata-ajuntament.barcelona.cat/data/dataset/808daafa-d9ce-48c0-925a-fa5afdb1ed41/"
    "resource/cd800462-f326-429f-a67a-c69b7fc4c50a/download"
)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def district_assets(archive: Path):
    with zipfile.ZipFile(archive) as source:
        polygons = json.loads(source.read("0301100100_UNITATS_ADM_POLIGONS.json"))
        points = json.loads(source.read("0301100100_UNITATS_ADM_PUNTS.json"))
    for data in (polygons, points):
        assert data["crs"]["properties"]["name"] == "EPSG:25831", "Unknown source CRS"
    selected = [
        feature
        for feature in polygons["features"]
        if feature["properties"]["TIPUS_UA"] == "DISTRICTE"
    ]
    assert len(selected) == 10
    assert {feature["properties"]["DISTRICTE"] for feature in selected} == {
        f"{index:02d}" for index in range(1, 11)
    }
    transform = Transformer.from_crs(25831, 4326, always_xy=True, allow_ballpark=False)
    features, controls = [], []
    for feature in sorted(selected, key=lambda feature: feature["properties"]["DISTRICTE"]):
        properties, geometry = feature["properties"], shape(feature["geometry"])
        assert geometry.is_valid and not geometry.is_empty, (
            "Invalid source district; do not repair implicitly"
        )
        code = properties["DISTRICTE"]
        slug = IDS[int(code) - 1]
        label_points = []
        for point in points["features"]:
            props = point["properties"]
            if props["TIPUS_UA"] != "DISTRICTE" or props["DISTRICTE"] != code:
                continue
            position = shape(point["geometry"])
            assert geometry.contains(position), "Source label outside its district"
            native = list(position.coords[0])[:2]
            lon, lat = transform.transform(*native, errcheck=True)
            label_points.append([lon, lat])
            controls.append(
                {
                    "source": "Ajuntament de Barcelona administrative label point",
                    "sourceFid": props["FID"],
                    "district": slug,
                    "name": props["NOM"],
                    "nativeEastingNorthing": native,
                    "longitude": lon,
                    "latitude": lat,
                }
            )
        assert label_points, "Missing official label points"
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "id": slug,
                    "code": code,
                    "name": properties["NOM"],
                    "labelPointsWgs84": label_points,
                },
                "geometry": feature["geometry"],
            }
        )
    union = unary_union([shape(feature["geometry"]) for feature in features])
    city = next(
        shape(feature["geometry"])
        for feature in polygons["features"]
        if feature["properties"]["TIPUS_UA"] == "TERME"
    )
    audit = {
        "districtCount": len(features),
        "officialLabelPointCount": len(controls),
        "allSourceDistrictsValid": True,
        "lookupCrs": "EPSG:25831",
        "districtUnionCitySymmetricDifferenceSquareMeters": union.symmetric_difference(city).area,
        "districtTotalAreaSquareMeters": union.area,
        "citySourceAreaSquareMeters": city.area,
        "topologyPolicy": (
            "Retain original valid geometries; "
            "no snapping, repair, simplification, or forced partition."
        ),
    }
    return (
        {"crs": "EPSG:25831", "municipalGeometry": mapping(city), "features": features},
        {"controls": controls},
        audit,
    )


def basemap_asset(pbf: Path):
    # Preparation dependency only; ordinary API installation does not need pyosmium.
    import osmium

    roads = {
        "motorway",
        "trunk",
        "primary",
        "secondary",
        "tertiary",
        "residential",
        "unclassified",
        "pedestrian",
    }
    names = {
        "Plaça de Catalunya",
        "Sagrada Família",
        "Plaça d'Espanya",
        "Parc de la Ciutadella",
        "Arc de Triomf",
    }

    def inside(lon, lat):
        return COVERAGE[0] <= lon <= COVERAGE[2] and COVERAGE[1] <= lat <= COVERAGE[3]

    class Extract(osmium.SimpleHandler):
        def __init__(self):
            super().__init__()
            self.features = []

        def node(self, node):
            if node.tags.get("name") in names and inside(node.location.lon, node.location.lat):
                self.features.append(
                    {
                        "type": "Feature",
                        "id": f"node/{node.id}",
                        "properties": {"layer": "named_reference", "name": node.tags["name"]},
                        "geometry": {
                            "type": "Point",
                            "coordinates": [node.location.lon, node.location.lat],
                        },
                    }
                )

        def way(self, way):
            tags = {
                key: way.tags[key]
                for key in ("name", "highway", "natural", "leisure")
                if key in way.tags
            }
            if tags.get("natural") == "coastline":
                layer = "coastline"
            elif tags.get("highway") in roads:
                layer = "road"
            elif tags.get("leisure") == "park":
                layer = "park_outline"
            elif tags.get("name") in names:
                layer = "named_reference_outline"
            else:
                return
            coordinates = [[node.lon, node.lat] for node in way.nodes if node.location.valid()]
            if len(coordinates) < 2 or not any(inside(*point) for point in coordinates):
                return
            assert len(coordinates) == len(way.nodes), (
                "Missing source nodes; do not bridge geometry gaps"
            )
            line = {"type": "LineString", "coordinates": coordinates}
            assert shape(line).is_valid, "Invalid source linework"
            self.features.append(
                {
                    "type": "Feature",
                    "id": f"way/{way.id}",
                    "properties": {"layer": layer, **tags},
                    "geometry": line,
                }
            )

    extract = Extract()
    with osmium.io.Reader(str(pbf)) as reader:
        timestamp = reader.header().get("osmosis_replication_timestamp")
    extract.apply_file(str(pbf), locations=True)
    extract.features.sort(key=lambda feature: feature["id"])
    return {"type": "FeatureCollection", "features": extract.features}, timestamp


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--city-archive", type=Path, required=True)
    parser.add_argument("--osm-pbf", type=Path, required=True)
    parser.add_argument("--cc-license", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=DESTINATION)
    parser.add_argument("--version", default="barcelona-2026-11-28.1")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    districts, controls, audit = district_assets(args.city_archive)
    basemap, timestamp = basemap_asset(args.osm_pbf)
    (args.output / "districts.json").write_bytes(encoded(districts))
    (args.output / "control-points.json").write_bytes(encoded(controls))
    (args.output / "basemap.geojson.gz").write_bytes(gzip.compress(encoded(basemap), mtime=0))
    shutil.copyfile(args.cc_license, args.output / "CC-BY-4.0.txt")
    shutil.copyfile(ROOT / "experiments/map_pdf/assets/ODbL-1.0.txt", args.output / "ODbL-1.0.txt")
    manifest = {
        "version": args.version,
        "coverageWgs84": COVERAGE,
        "boundaryToleranceMeters": 0.5,
        "districtSource": {
            "publisher": "Ajuntament de Barcelona / CartoBCN",
            "url": ADMIN_URL,
            "downloadFormat": "ZIP containing two GeoJSON files",
            "catalogUrl": "https://opendata-ajuntament.barcelona.cat/data/en/dataset/20170706-districtes-barris",
            "license": "CC-BY-4.0",
            "licenseUrl": "https://creativecommons.org/licenses/by/4.0/",
            "distributionLastModified": "2021-12-01T08:50:10.383187",
            "archiveSha256": hashlib.sha256(args.city_archive.read_bytes()).hexdigest(),
            "modifications": (
                "Selected ten district polygons, municipal boundary, and twelve label points; "
                "canonical IDs added; native polygon coordinates preserved; "
                "label coordinates reprojected to WGS84."
            ),
        },
        "basemapSource": {
            "publisher": "OpenStreetMap contributors via BBBike",
            "url": "https://download.bbbike.org/osm/bbbike/Barcelona/Barcelona.osm.pbf",
            "license": "ODbL-1.0",
            "licenseUrl": "https://opendatacommons.org/licenses/odbl/1-0/",
            "osmBaseTimestamp": timestamp,
            "pbfSha256": hashlib.sha256(args.osm_pbf.read_bytes()).hexdigest(),
            "featureCount": len(basemap["features"]),
            "modifications": (
                "Selected whole intersecting ways and named nodes; public tags reduced; "
                "original WGS84 coordinates; park outlines retained as lines, no inferred fills."
            ),
        },
        "attribution": [
            "© OpenStreetMap contributors — ODbL 1.0 — https://www.openstreetmap.org/copyright",
            "Districts: Ajuntament de Barcelona / CartoBCN — CC BY 4.0 — "
            "https://creativecommons.org/licenses/by/4.0/",
            "Source: https://opendata-ajuntament.barcelona.cat/data/en/dataset/20170706-districtes-barris"
            " — selected geometry, added IDs, reprojected label points.",
        ],
        "topologyAudit": audit,
        "sha256": {
            name: hashlib.sha256((args.output / name).read_bytes()).hexdigest()
            for name in (
                "districts.json",
                "control-points.json",
                "basemap.geojson.gz",
                "CC-BY-4.0.txt",
                "ODbL-1.0.txt",
            )
        },
    }
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        f"Prepared {len(districts['features'])} districts, {len(controls['controls'])} controls, "
        f"and {len(basemap['features'])} unmarked basemap features."
    )


if __name__ == "__main__":
    main()
