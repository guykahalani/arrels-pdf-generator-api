"""Clip an explicitly downloaded BBBike PBF; this command makes no network requests."""

import argparse
import gzip
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import osmium
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ASSETS = Path(__file__).resolve().parent / "assets"
BBOX = [41.34, 2.09, 41.46, 2.23]
ROADS = {
    "motorway",
    "trunk",
    "primary",
    "secondary",
    "tertiary",
    "residential",
    "unclassified",
    "pedestrian",
}
CONTROLS = {
    "Plaça de Catalunya",
    "Sagrada Família",
    "Plaça d'Espanya",
    "Parc de la Ciutadella",
    "Temple Expiatori de la Sagrada Família",
    "Basílica de la Sagrada Família",
    "Arc de Triomf",
}


def inside(lon, lat):
    return BBOX[1] <= lon <= BBOX[3] and BBOX[0] <= lat <= BBOX[2]


class Extract(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.elements = []

    def node(self, node):
        if node.tags.get("name") in CONTROLS and inside(node.location.lon, node.location.lat):
            self.elements.append(
                {
                    "type": "node",
                    "id": node.id,
                    "tags": {"name": node.tags["name"]},
                    "lon": node.location.lon,
                    "lat": node.location.lat,
                }
            )

    def way(self, way):
        tags = {
            key: way.tags[key]
            for key in ("name", "highway", "natural", "leisure")
            if key in way.tags
        }
        if not (
            tags.get("highway") in ROADS
            or tags.get("natural") == "coastline"
            or tags.get("leisure") == "park"
            or tags.get("name") in CONTROLS
        ):
            return
        geometry = [
            {"lon": node.lon, "lat": node.lat} for node in way.nodes if node.location.valid()
        ]
        if len(geometry) < 2 or not any(inside(point["lon"], point["lat"]) for point in geometry):
            return
        self.elements.append(
            {
                "type": "way",
                "id": way.id,
                "tags": tags,
                "geometry": geometry,
                "bounds": {
                    "minlon": min(p["lon"] for p in geometry),
                    "maxlon": max(p["lon"] for p in geometry),
                    "minlat": min(p["lat"] for p in geometry),
                    "maxlat": max(p["lat"] for p in geometry),
                },
            }
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pbf", type=Path, required=True)
    args = parser.parse_args()
    for label, weight in (("Regular", 400), ("Bold", 700)):
        font = TTFont(ASSETS / "NotoSans.ttf", recalcTimestamp=False)
        static = instantiateVariableFont(font, {"wght": weight, "wdth": 100}, updateFontNames=True)
        static.save(ASSETS / f"NotoSans-{label}.ttf")
    extract = Extract()
    with osmium.io.Reader(str(args.pbf)) as reader:
        header = reader.header()
        timestamp = header.get("osmosis_replication_timestamp")
    extract.apply_file(str(args.pbf), locations=True)
    extract.elements.sort(key=lambda element: (element["type"], element["id"]))
    raw = json.dumps(
        {
            "copyright": "© OpenStreetMap contributors; ODbL 1.0",
            "license": "https://opendatacommons.org/licenses/odbl/1-0/",
            "elements": extract.elements,
        },
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode()
    (ASSETS / "barcelona-osm.json.gz").write_bytes(gzip.compress(raw, mtime=0))
    manifest = {
        "retrievedAt": datetime.now(UTC).isoformat(),
        "osm": {
            "sourceUrl": "https://download.bbbike.org/osm/bbbike/Barcelona/Barcelona.osm.pbf",
            "sourceSha256": hashlib.sha256(args.pbf.read_bytes()).hexdigest(),
            "sourceMd5": hashlib.md5(args.pbf.read_bytes(), usedforsecurity=False).hexdigest(),
            "osmBaseTimestamp": timestamp or None,
            "sourceBytes": args.pbf.stat().st_size,
            "snapshotFile": "barcelona-osm.json.gz",
            "rawSha256": hashlib.sha256(raw).hexdigest(),
            "bboxSouthWestNorthEast": BBOX,
            "license": "ODbL-1.0",
            "licenseUrl": "https://opendatacommons.org/licenses/odbl/1-0/",
            "extraction": (
                "prepare_assets.py: selected roads, parks, coastline, landmark nodes/ways; "
                "original coordinates, whole intersecting ways, minimal public tags; no relations"
            ),
            "attribution": "© OpenStreetMap contributors — https://www.openstreetmap.org/copyright",
        },
        "font": {
            **json.loads((ASSETS / "font-source.json").read_text()),
            "family": "Noto Sans",
            "license": "SIL-OFL-1.1",
            "modification": (
                "Static Regular/Bold instances made with fontTools; wght=400/700, wdth=100."
            ),
        },
        "sha256": {
            name: hashlib.sha256((ASSETS / name).read_bytes()).hexdigest()
            for name in (
                "barcelona-osm.json.gz",
                "NotoSans.ttf",
                "NotoSans-Regular.ttf",
                "NotoSans-Bold.ttf",
                "NotoSans-OFL.txt",
                "ODbL-1.0.txt",
                "font-source.json",
            )
        },
    }
    (ASSETS / "sources.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(f"Prepared {len(extract.elements)} map features; {len(raw)} raw bytes.")


if __name__ == "__main__":
    main()
