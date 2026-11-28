# Barcelona geography bundle — barcelona-2026-11-28.1

This directory is packaged with the application wheel. It contains geographic reference data, not Arrels resource records or publication approval. [manifest.json](manifest.json) records versions, bounds, modifications, source fingerprints, topology measurements, and SHA-256 hashes. The runtime loader verifies the required files before returning cached immutable geometry.

| File | Coordinates and role | License |
| --- | --- | --- |
| `districts.json` | Original EPSG:25831 district polygons and municipal outline; canonical district IDs; official label points additionally transformed to WGS84. This application asset is not RFC 7946 GeoJSON. | CC BY 4.0 |
| `control-points.json` | Twelve independent official district-label positions with native eastings/northings, transformed longitude/latitude, source FID, and expected district code. | CC BY 4.0 |
| `basemap.geojson.gz` | Unmarked WGS84 GeoJSON: 47,734 road, coastline, park-outline and named-reference features. Whole intersecting ways retain their original coordinates. | ODbL 1.0 |
| `CC-BY-4.0.txt`, `ODbL-1.0.txt` | License texts retained with the assets. | Respective license texts |

## District source and attribution

District polygons, municipal outline, and label points are supplied by **Ajuntament de Barcelona / CartoBCN**, through [Unitats administratives de la ciutat de Barcelona](https://opendata-ajuntament.barcelona.cat/data/en/dataset/20170706-districtes-barris). The official API identified the GeoJSON distribution `cd800462-f326-429f-a67a-c69b7fc4c50a`, its [download](https://opendata-ajuntament.barcelona.cat/data/dataset/808daafa-d9ce-48c0-925a-fa5afdb1ed41/resource/cd800462-f326-429f-a67a-c69b7fc4c50a/download), and **CC BY 4.0** licensing. The [Spanish government catalog](https://datos.gob.es/ca/catalogo/l01080193-unidades-administrativas-de-la-ciudad-de-barcelona) independently lists the publisher, distribution, and license. The distribution metadata says last modified **2021-12-01**; retrieval/versioning on 2026-11-28 does not make it 2026 survey data.

The download is a ZIP containing `0301100100_UNITATS_ADM_POLIGONS.json` and `0301100100_UNITATS_ADM_PUNTS.json`, both declaring EPSG:25831. Ten district polygons, one municipal geometry, and twelve district label points were selected. Other administrative levels and unused properties were removed. Leading-zero district codes `01`–`10` map explicitly to the T001 identifiers. Polygon coordinates/topology are preserved: no simplification, repair, snapping, or forced partition. Label points were reprojected to WGS84 using explicit longitude/latitude order. These modifications are recorded in the manifest.

Retain the attribution to Ajuntament de Barcelona / CartoBCN, the source link, [CC BY 4.0 link](https://creativecommons.org/licenses/by/4.0/), and modification notice when distributing these data or maps using them. A license copy is included in [CC-BY-4.0.txt](CC-BY-4.0.txt). This attribution is separate from the OSM layer credit.

## Basemap source and attribution

The basemap is a derived **OpenStreetMap database extract, © OpenStreetMap contributors, made available under ODbL 1.0**. The source is [BBBike's Barcelona PBF](https://download.bbbike.org/osm/bbbike/Barcelona/), with header timestamp **2026-11-21T00:00:00Z**, the same input used by T006. Its SHA-256 is in the manifest. The bounded extract covers west/south/east/north **1.97, 41.28, 2.31, 41.51**, including context around the complete city footprint. The regional upstream PBF is not committed; the derived database is supplied here in full with its preparation script and [ODbL copy](ODbL-1.0.txt).

Selected streets, coastline, park outlines, and named nodes/ways keep their original OSM coordinates/IDs. Unused tags are removed. Park outlines remain lines, avoiding invented fills/holes from incomplete multipolygon relations. Named reference features can include stations or road features bearing landmark names; do not interpret every name as a surveyed monument position. No map tiles, annual-guide image, Google Maps imagery, or real service records are included.

Maps must retain `© OpenStreetMap contributors`, ODbL attribution, and the printable URL `https://www.openstreetmap.org/copyright`, following [OSM's copyright guidance](https://www.openstreetmap.org/copyright). `GeographyBundle.attribution` supplies both layers' printable credits. Do not apply ODbL to the independent City Council source, application code, or fictional resource records merely because they are shown together.

## Preparation and update policy

The source-checkout recipe is `python -m scripts.prepare_geography --city-archive /path/to/download --osm-pbf /path/to/Barcelona.osm.pbf --cc-license /path/to/CC-BY-4.0.txt`. It reads explicit local downloads and makes no network requests. Pyosmium is a preparation dependency in the optional spike environment; runtime lookup only needs the packaged data, Shapely, and pyproj.

For a refresh, inspect the source catalog/license/CRS, explicitly download new inputs, and pass a new `--version`. Review source dates/hashes, geometry validity, registry completeness, topology changes, fixture district results, and wheel contents. Never update geography during a guide request. Keep a prior bundle/source fingerprint available to reproduce historical output. Source-boundary changes or changed canonical IDs require a reviewed integration decision, not a nearest-district fallback.

The original source download is not assumed to match later rolling downloads. The pinned normalized bundle is the runtime authority for this version; Arrels confirmation of authoritative operational coordinates/district mappings remains T029. See the [geography guide](../../../docs/geography/README.md) in the source repository for APIs, diagnostics, and tests.
