"""Explicit coordinate order and map viewport transformations."""

import math
from dataclasses import dataclass

from pyproj import Transformer

from app.models.diagnostics import Diagnostic

WGS_TO_LOCAL = Transformer.from_crs(4326, 25831, always_xy=True, allow_ballpark=False)
LOCAL_TO_WGS = Transformer.from_crs(25831, 4326, always_xy=True, allow_ballpark=False)
WGS_TO_MAP = Transformer.from_crs(4326, 3857, always_xy=True)
MAP_TO_WGS = Transformer.from_crs(3857, 4326, always_xy=True)


class GeographyError(ValueError):
    """A safe diagnostic; callers may prefix its relative location field path."""

    def __init__(self, code: str, message: str, field: str = "/location"):
        self.issue = Diagnostic(code=code, message=message, field=field)
        super().__init__(message)


@dataclass(frozen=True)
class Coordinates:
    latitude: float
    longitude: float

    def __post_init__(self):
        for name, value, limit in (
            ("latitude", self.latitude, 90),
            ("longitude", self.longitude, 180),
        ):
            if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > limit:
                raise GeographyError(
                    "INVALID_COORDINATES",
                    f"Supply a finite numeric {name} within WGS84 bounds.",
                    f"/location/{name}",
                )

    def local(self) -> tuple[float, float]:
        return WGS_TO_LOCAL.transform(self.longitude, self.latitude, errcheck=True)

    def web_mercator(self) -> tuple[float, float]:
        if abs(self.latitude) > 85.05112878:
            raise GeographyError(
                "UNPROJECTABLE_COORDINATES", "Latitude exceeds Web Mercator coverage."
            )
        return WGS_TO_MAP.transform(self.longitude, self.latitude, errcheck=True)


@dataclass(frozen=True)
class Bounds:
    west: float
    south: float
    east: float
    north: float

    def __post_init__(self):
        Coordinates(self.south, self.west)
        Coordinates(self.north, self.east)
        if not (self.west < self.east and self.south < self.north):
            raise GeographyError(
                "INVALID_MAP_BOUNDS", "Supply increasing longitude/latitude bounds."
            )

    def covers(self, point: Coordinates) -> bool:
        return (
            self.west <= point.longitude <= self.east and self.south <= point.latitude <= self.north
        )

    def covers_bounds(self, other: Bounds) -> bool:
        return self.covers(Coordinates(other.south, other.west)) and self.covers(
            Coordinates(other.north, other.east)
        )


@dataclass(frozen=True)
class Viewport:
    left: float
    bottom: float
    right: float
    top: float
    width: int
    height: int

    @property
    def bounds(self) -> Bounds:
        west, south = MAP_TO_WGS.transform(self.left, self.bottom)
        east, north = MAP_TO_WGS.transform(self.right, self.top)
        return Bounds(west, south, east, north)

    def pixel(self, point: Coordinates) -> tuple[float, float]:
        x, y = point.web_mercator()
        return (x - self.left) / (self.right - self.left) * self.width, (self.top - y) / (
            self.top - self.bottom
        ) * self.height


def viewport_for(
    points: list[Coordinates],
    coverage: Bounds,
    *,
    width: int = 1400,
    height: int = 1100,
    padding: float = 0.08,
    min_span_m: float = 500,
) -> Viewport:
    if not points:
        raise GeographyError("EMPTY_MAP_SELECTION", "Supply at least one map location.")
    if (
        type(width) is not int
        or type(height) is not int
        or width <= 0
        or height <= 0
        or type(padding) not in (int, float)
        or not math.isfinite(padding)
        or padding < 0
        or type(min_span_m) not in (int, float)
        or not math.isfinite(min_span_m)
        or min_span_m <= 0
    ):
        raise GeographyError(
            "INVALID_MAP_BOUNDS", "Supply positive dimensions/span and finite padding."
        )
    if not all(coverage.covers(point) for point in points):
        raise GeographyError("MAP_OUTSIDE_COVERAGE", "A location exceeds the bundled map coverage.")
    xs, ys = zip(*(point.web_mercator() for point in points), strict=True)
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    span_x, span_y = max(max(xs) - min(xs), min_span_m), max(max(ys) - min(ys), min_span_m)
    span_y = max(span_y, span_x * height / width) * (1 + 2 * padding)
    span_x = span_y * width / height
    result = Viewport(
        cx - span_x / 2, cy - span_y / 2, cx + span_x / 2, cy + span_y / 2, width, height
    )
    if not coverage.covers_bounds(result.bounds):
        raise GeographyError(
            "MAP_OUTSIDE_COVERAGE", "The required map context exceeds bundled coverage."
        )
    return result
