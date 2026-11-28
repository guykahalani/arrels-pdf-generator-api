# Third-party prototype assets

These assets are for T006's offline map/PDF experiment. They are separate from the fictional resource data and from any future official Arrels brand assets.

## OpenStreetMap geometry

`barcelona-osm.json.gz` contains a clipped, reduced OpenStreetMap database extract. **© OpenStreetMap contributors. This database extract is made available under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/).** A copy is included in [ODbL-1.0.txt](ODbL-1.0.txt). The derived extract is distributed under that license; this notice does not assign a license to the application's code or the independent fictional service fixtures.

Source: [BBBike's Barcelona downloads](https://download.bbbike.org/osm/bbbike/Barcelona/), specifically its `Barcelona.osm.pbf`. The downloaded source's header reports **2026-11-21T00:00:00Z**. Its MD5 matched the provider's [published checksum](https://download.bbbike.org/osm/bbbike/Barcelona/CHECKSUM.txt) when inspected. SHA-256, original size, bounding box, font sources, and derived-file checksums are recorded in [sources.json](sources.json).

The transformation retains selected street classes, parks, coastline, and named landmark nodes/ways intersecting latitude 41.34–41.46, longitude 2.09–2.23. Coordinates and OSM IDs remain original; tags are reduced to the small set used by the prototype. Whole intersecting ways can extend beyond the box. Relations, administrative boundaries, and most POIs are excluded. This is a prototype extract, not a complete Barcelona database or navigation product.

The original approximately 70 MB PBF is not committed. The derived data is supplied here in full under ODbL with the extraction procedure in [prepare_assets.py](../prepare_assets.py). No map tiles, Google Maps imagery, or annual-guide map image are used. The attempted Overpass queries did not supply any of this asset: the main server returned 502 and the alternative instance timed out.

Map PDFs display `© OpenStreetMap contributors`, `ODbL 1.0`, and the printable URL `https://www.openstreetmap.org/copyright`, following the [OSM copyright guidance](https://www.openstreetmap.org/copyright). Preserve that credit when sharing the samples or deriving further map assets. Data refresh is an explicit preparation step; rendering never contacts BBBike or Overpass.

## Noto Sans

`NotoSans.ttf` comes from [Google Fonts' Noto Sans directory at a pinned commit](https://github.com/google/fonts/tree/8b0a1d0f5983c89bc2b93f1b5fb55f9e252744b5/ofl/notosans). Copyright 2022 The Noto Project Authors. It is distributed under the **SIL Open Font License 1.1**, copied in [NotoSans-OFL.txt](NotoSans-OFL.txt). [font-source.json](font-source.json) records the exact download and license URLs.

`NotoSans-Regular.ttf` and `NotoSans-Bold.ttf` are modified static instances made from that variable font with fontTools 4.69.1, using `wdth=100` and `wght=400`/`700`, updating the instance names. They retain the source notices and are supplied under the same OFL. The included license permits bundling and document embedding subject to its conditions; the generated PDFs do not require redistributing a system font. Noto Sans is a demonstration choice, not confirmed Arrels typography.

## Rebuilding

Use the pinned experiment environment described in [the experiment instructions](../README.md). Download the provider's PBF explicitly, then run:

```sh
python -m experiments.map_pdf.prepare_assets --pbf /path/to/Barcelona.osm.pbf
```

This rebuilds the clipped database, static fonts, and checksum manifest without making network requests. The upstream PBF is a rolling download; future data will differ. Retain the supplied extract and manifest to reproduce this experiment's data exactly. Verify any replacement variable font/license against the pinned URLs and recorded hashes before rebuilding. No real resource information is obtained from these map assets.
