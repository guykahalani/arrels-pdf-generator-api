"""Deterministic printable map frames and callouts; never move geographical anchors."""

import math
from dataclasses import dataclass

from app.geography.coordinates import Coordinates, GeographyError, Viewport, viewport_for
from app.models.document import MapLocation

WIDTH, HEIGHT = 1000, 800
PRINT_WIDTH_MM = 180
MAX_GROUND_SPAN_M = 3500
MAX_MARKERS = 12
MAX_CALLOUT = 140  # 25.2 mm at the documented print width.


@dataclass(frozen=True)
class Marker:
    resource_id: str
    number: int
    anchor: tuple[float, float]
    badge: tuple[float, float]
    radius: float


@dataclass(frozen=True)
class DetailLayout:
    id: str
    locations: tuple[MapLocation, ...]
    viewport: Viewport
    markers: tuple[Marker, ...]


def point(location: MapLocation) -> Coordinates:
    return Coordinates(location.location.latitude, location.location.longitude)


def ground_scale(view: Viewport) -> float:
    """Approximate ground metres per SVG unit at the centre latitude (Mercator)."""
    latitude = (view.bounds.south + view.bounds.north) / 2
    return (view.right - view.left) / view.width * math.cos(math.radians(latitude))


def segment_distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    if dx == dy == 0:
        return math.dist(p, a)
    fraction = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.dist(p, (a[0] + fraction * dx, a[1] + fraction * dy))


def _crosses(a, b, c, d):
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    crosses = side(a, b, c) * side(a, b, d) < -1e-6 and side(c, d, a) * side(c, d, b) < -1e-6
    if not crosses:
        return False
    denominator = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
    fraction = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / denominator
    intersection = (a[0] + fraction * (b[0] - a[0]), a[1] + fraction * (b[1] - a[1]))
    # Lines may meet inside an unresolved dot cluster (2.16 mm at print width),
    # but must not cross farther along the callouts. Actual dots are never moved.
    return max(math.dist(intersection, a), math.dist(intersection, c)) > 12


def place_markers(
    locations: tuple[MapLocation, ...], view: Viewport, *, prefix: str = ""
) -> tuple[Marker, ...]:
    anchors = tuple(view.pixel(point(location)) for location in locations)
    radii = tuple(max(22, len(prefix + str(location.map_number)) * 7 + 3) for location in locations)
    placed = []
    for index, location in enumerate(locations):
        anchor, radius = anchors[index], radii[index]
        if radius > 45:
            raise GeographyError(
                "MAP_LAYOUT_UNAVAILABLE", "Map numbers exceed printable badge size."
            )
        crowded = sum(math.dist(anchor, p) < 12 for p in anchors) >= 5
        distances = (115, MAX_CALLOUT, 85, 55, 0) if crowded else (0, 55, 85, 115, MAX_CALLOUT)
        for distance in distances:
            found = False
            for degrees in range(0, 360, 15):
                angle = math.radians(degrees)
                badge = (
                    anchor[0] + distance * math.cos(angle),
                    anchor[1] + distance * math.sin(angle),
                )
                if not (
                    radius + 8 < badge[0] < view.width - radius - 8
                    and radius + 8 < badge[1] < view.height - radius - 8
                ):
                    continue
                # A displaced badge must not cover any true position, including its own.
                if not prefix and any(
                    (other != index or distance != 0) and math.dist(badge, p) < radius + 8
                    for other, p in enumerate(anchors)
                ):
                    continue
                if any(
                    math.dist(badge, old.badge) < radius + old.radius + 8
                    or (
                        not prefix
                        and (
                            segment_distance(old.badge, anchor, badge) < old.radius + 5
                            or segment_distance(badge, old.anchor, old.badge) < radius + 5
                            or _crosses(anchor, badge, old.anchor, old.badge)
                        )
                    )
                    for old in placed
                ):
                    continue
                # Do not draw a leader through an unrelated anchor. Coincident points share a dot.
                if not prefix and any(
                    math.dist(anchor, p) > 12 and segment_distance(p, anchor, badge) < 6
                    for p in anchors
                ):
                    continue
                placed.append(
                    Marker(location.resource_id, location.map_number, anchor, badge, radius)
                )
                found = True
                break
            if found:
                break
        else:
            raise GeographyError(
                "MAP_LAYOUT_UNAVAILABLE", "Number callouts need an additional detail map."
            )
    return tuple(placed)


def detail_layouts(locations: tuple[MapLocation, ...], coverage) -> tuple[DetailLayout, ...]:
    """Merge nearby groups, then split unresolved callouts; preserve composition numbers."""
    groups = []

    def frame(group):
        return viewport_for([point(item) for item in group], coverage, width=WIDTH, height=HEIGHT)

    def partition(group):
        view = frame(group)
        fits = len(group) <= MAX_MARKERS and ground_scale(view) * WIDTH <= MAX_GROUND_SPAN_M
        if fits:
            try:
                markers = place_markers(group, view)
            except GeographyError as error:
                if error.issue.code != "MAP_LAYOUT_UNAVAILABLE" or len(group) == 1:
                    raise
            else:
                groups.append((group, view, markers))
                return
        if len(group) == 1:
            raise GeographyError(
                "MAP_LAYOUT_UNAVAILABLE", "A location needs unsupported map context."
            )
        positions = [point(item).web_mercator() for item in group]
        axis = int(
            max(p[1] for p in positions) - min(p[1] for p in positions)
            > max(p[0] for p in positions) - min(p[0] for p in positions)
        )
        ordered = sorted(
            group, key=lambda item: (point(item).web_mercator()[axis], item.map_number)
        )
        middle = len(ordered) // 2
        partition(tuple(sorted(ordered[:middle], key=lambda item: item.map_number)))
        partition(tuple(sorted(ordered[middle:], key=lambda item: item.map_number)))

    # Nearest-group merging keeps a close pair together even when a distant location
    # lies on the other side of a median split. Tie-breaking uses composition order.
    clusters = [(location,) for location in sorted(locations, key=lambda item: item.map_number)]
    while len(clusters) > 1:
        candidates = []
        for i, first in enumerate(clusters):
            for j in range(i + 1, len(clusters)):
                combined = first + clusters[j]
                if len(combined) > MAX_MARKERS:
                    continue
                view = frame(combined)
                span = ground_scale(view) * WIDTH
                if span <= MAX_GROUND_SPAN_M:
                    candidates.append((span, i, j))
        if not candidates:
            break
        _, i, j = min(candidates)
        clusters[i] = tuple(sorted(clusters[i] + clusters[j], key=lambda item: item.map_number))
        clusters.pop(j)
    for cluster in sorted(clusters, key=lambda group: group[0].map_number):
        partition(cluster)
    return tuple(
        DetailLayout(f"D{index}", group, view, markers)
        for index, (group, view, markers) in enumerate(groups, start=1)
    )
