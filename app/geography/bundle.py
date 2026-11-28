"""Load checked, versioned geography and resolve districts without geocoding."""

import gzip
import hashlib
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from types import MappingProxyType
from typing import Literal, get_args

from shapely.errors import GEOSException
from shapely.geometry import Point, shape
from shapely.geometry.base import BaseGeometry

from app.geography.coordinates import Bounds, Coordinates, GeographyError
from app.models.taxonomy import District


@dataclass(frozen=True)
class DistrictGeometry:
    id: District
    code: str
    name: str
    geometry: BaseGeometry  # EPSG:25831, kept at source precision for lookup.
    label_points: tuple[Coordinates, ...]


@dataclass(frozen=True)
class MapFeature:
    id: str
    geometry: BaseGeometry  # WGS84 longitude, latitude.
    properties: Mapping[str, str]


@dataclass(frozen=True)
class DistrictResolution:
    district: District
    method: Literal["coordinates", "approved_mapping"]
    candidates: tuple[District, ...] = ()


@dataclass(frozen=True)
class GeographyBundle:
    version: str
    coverage: Bounds
    districts: tuple[DistrictGeometry, ...]
    basemap: tuple[MapFeature, ...]
    attribution: tuple[str, ...]
    boundary_tolerance_m: float = 0.5
    municipality: BaseGeometry | None = None

    def resolve_district(
        self,
        coordinates: Coordinates,
        *,
        approved_mapping: District | None = None,
    ) -> DistrictResolution:
        """Assumes externally verified coordinates; never verifies an address or grants approval.

        An approved mapping can choose among boundary candidates, but cannot contradict
        a clear interior result or extend geographical coverage.
        """
        if not self.coverage.covers(coordinates):
            raise GeographyError(
                "MAP_OUTSIDE_COVERAGE", "Location exceeds the bundled map coverage."
            )
        if approved_mapping is not None and approved_mapping not in get_args(District):
            raise GeographyError(
                "UNKNOWN_DISTRICT", "Use a supported canonical district identifier."
            )
        point = Point(*coordinates.local())
        inside = [district.id for district in self.districts if district.geometry.contains(point)]
        near = [
            district.id
            for district in self.districts
            if district.geometry.boundary.distance(point) <= self.boundary_tolerance_m
        ]
        candidates = tuple(sorted(set(inside + near)))
        if not candidates:
            if self.municipality is not None and self.municipality.covers(point):
                raise GeographyError(
                    "DISTRICT_UNRESOLVED",
                    "City geometry covers this point but district geometry does not; "
                    "review the data version.",
                    "/location/district",
                )
            raise GeographyError(
                "OUTSIDE_BARCELONA", "Location is outside the supplied district geometries."
            )
        if approved_mapping is not None:
            if approved_mapping not in candidates:
                raise GeographyError(
                    "DISTRICT_MISMATCH",
                    "Approved district conflicts with the supplied coordinate.",
                    "/location/district",
                )
            return DistrictResolution(
                approved_mapping, "approved_mapping", candidates if near or len(inside) != 1 else ()
            )
        if near or len(inside) != 1:
            raise GeographyError(
                "DISTRICT_BOUNDARY_UNRESOLVED",
                "Location is on/near a boundary or overlap; supply an approved district mapping "
                "consistent with: " + ", ".join(candidates) + ".",
                "/location/district",
            )
        return DistrictResolution(inside[0], "coordinates")

    def validate_location(self, coordinates: Coordinates, district: District) -> DistrictResolution:
        """Check a canonical district; it is not an approved boundary override."""
        if district not in get_args(District):
            raise GeographyError(
                "UNKNOWN_DISTRICT", "Use a canonical district identifier.", "/location/district"
            )
        result = self.resolve_district(coordinates)
        if result.district != district:
            raise GeographyError(
                "DISTRICT_MISMATCH",
                "District and verified coordinate disagree.",
                "/location/district",
            )
        return result


def _load_bundle(directory) -> GeographyBundle:
    try:
        manifest = json.loads(directory.joinpath("manifest.json").read_text())
        tolerance = manifest["boundaryToleranceMeters"]
        if type(tolerance) not in (int, float) or not math.isfinite(tolerance) or tolerance < 0:
            raise ValueError("Invalid boundary policy")
        required = {
            "districts.json",
            "control-points.json",
            "basemap.geojson.gz",
            "CC-BY-4.0.txt",
            "ODbL-1.0.txt",
        }
        if set(manifest["sha256"]) != required:
            raise ValueError("Incomplete asset integrity manifest")
        for name, expected in manifest["sha256"].items():
            if "/" in name or "\\" in name:
                raise ValueError("Invalid asset filename")
            data = directory.joinpath(name).read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError("Asset checksum mismatch")
        district_data = json.loads(directory.joinpath("districts.json").read_text())
        if district_data["crs"] != "EPSG:25831":
            raise ValueError("Unexpected district coordinate system")
        municipality = shape(district_data["municipalGeometry"])
        if not municipality.is_valid or municipality.is_empty:
            raise ValueError("Invalid municipal geometry")
        districts = tuple(
            DistrictGeometry(
                id=feature["properties"]["id"],
                code=feature["properties"]["code"],
                name=feature["properties"]["name"],
                geometry=shape(feature["geometry"]),
                label_points=tuple(
                    Coordinates(latitude=p[1], longitude=p[0])
                    for p in feature["properties"]["labelPointsWgs84"]
                ),
            )
            for feature in district_data["features"]
        )
        if len(districts) != 10 or {district.id for district in districts} != set(
            get_args(District)
        ):
            raise ValueError("Incomplete district registry")
        if any(
            not district.geometry.is_valid
            or district.geometry.is_empty
            or district.geometry.geom_type not in ("Polygon", "MultiPolygon")
            for district in districts
        ):
            raise ValueError("Invalid district geometry")
        raw = gzip.decompress(directory.joinpath("basemap.geojson.gz").read_bytes())
        features = json.loads(raw)["features"]
        basemap = tuple(
            MapFeature(
                id=feature["id"],
                geometry=shape(feature["geometry"]),
                properties=MappingProxyType(feature["properties"]),
            )
            for feature in features
        )
        if not basemap or any(
            feature.geometry.is_empty or not feature.geometry.is_valid for feature in basemap
        ):
            raise ValueError("Missing/invalid basemap geometry")
        return GeographyBundle(
            version=manifest["version"],
            coverage=Bounds(*manifest["coverageWgs84"]),
            districts=districts,
            basemap=basemap,
            attribution=tuple(manifest["attribution"]),
            boundary_tolerance_m=manifest["boundaryToleranceMeters"],
            municipality=municipality,
        )
    except (OSError, ValueError, KeyError, TypeError, EOFError, GEOSException) as error:
        raise GeographyError(
            "GEOGRAPHY_ASSET_UNAVAILABLE",
            "Bundled geography is missing or invalid; restore the versioned assets.",
        ) from error


@lru_cache(maxsize=1)
def load_geography() -> GeographyBundle:
    """Immutable cached assets loaded on demand; no network/database dependencies."""
    return _load_bundle(files("app.geography").joinpath("data"))
