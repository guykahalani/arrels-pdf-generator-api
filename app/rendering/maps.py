"""Offline vector maps for the public composition model, independent of HTML/PDF transport."""

import html
import math
import textwrap
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

from shapely.geometry import box
from shapely.strtree import STRtree

from app.geography.bundle import GeographyBundle, load_geography
from app.geography.coordinates import (
    LOCAL_TO_WGS,
    WGS_TO_MAP,
    Bounds,
    Coordinates,
    GeographyError,
    Viewport,
    viewport_for,
)
from app.models.document import GuideDocument
from app.rendering.map_layout import (
    HEIGHT,
    PRINT_WIDTH_MM,
    WIDTH,
    DetailLayout,
    Marker,
    detail_layouts,
    ground_scale,
    place_markers,
    point,
    segment_distance,
)


@dataclass(frozen=True)
class MapPanel:
    id: str
    kind: Literal["overview", "detail"]
    viewport: Viewport
    markers: tuple[Marker, ...]
    svg: str


@dataclass(frozen=True)
class MapReference:
    resource_id: str
    map_number: int
    panel_id: str


@dataclass(frozen=True)
class GuideMaps:
    panels: tuple[MapPanel, ...]
    references: tuple[MapReference, ...]
    attribution: tuple[str, ...]
    print_width_mm: int = PRINT_WIDTH_MM


@dataclass(frozen=True)
class GuideMapPlan:
    geography: GeographyBundle
    layouts: tuple[DetailLayout, ...]
    overview: Viewport | None


@dataclass(frozen=True)
class _Cartography:
    bundle: GeographyBundle
    index: STRtree


@lru_cache(maxsize=1)
def _default_cartography() -> _Cartography:
    bundle = load_geography()
    return _Cartography(bundle, STRtree([feature.geometry for feature in bundle.basemap]))


def _text(x, y, value, size=19, **attributes):
    attrs = " ".join(
        f'{key.replace("_", "-")}="{html.escape(str(value), quote=True)}"'
        for key, value in attributes.items()
    )
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" {attrs}>{html.escape(str(value))}</text>'
    )


def _path(coordinates, view, native=False):
    positions = list(coordinates)
    xs, ys = zip(*(p[:2] for p in positions), strict=True)
    if native:
        xs, ys = LOCAL_TO_WGS.transform(xs, ys, errcheck=True)
    xs, ys = WGS_TO_MAP.transform(xs, ys, errcheck=True)
    return " ".join(
        f"{'M' if index == 0 else 'L'}"
        f"{(x - view.left) / (view.right - view.left) * view.width:.2f},"
        f"{(view.top - y) / (view.top - view.bottom) * view.height:.2f}"
        for index, (x, y) in enumerate(zip(xs, ys, strict=True))
    )


class _Labels:
    def __init__(self, view, markers, reserved=()):
        self.view, self.markers = view, markers
        self.boxes = list(reserved)
        self.parts = []

    def add(self, x, y, value, size, *, weight="normal", symbol=False):
        # Conservative box estimates keep context labels clear of numbers and leader lines.
        width = len(value) * size * 0.64 + (16 if symbol else 0)
        bounds = (x - 5, y - size - 3, x + width + 5, y + 5)
        if not (
            8 < bounds[0] < bounds[2] < self.view.width - 8
            and 8 < bounds[1] < bounds[3] < self.view.height - 8
        ):
            return False
        if any(
            not (bounds[2] < b[0] or bounds[0] > b[2] or bounds[3] < b[1] or bounds[1] > b[3])
            for b in self.boxes
        ):
            return False
        centre = ((bounds[0] + bounds[2]) / 2, (bounds[1] + bounds[3]) / 2)
        for marker in self.markers:
            bx, by = marker.badge
            if (
                bounds[0] - marker.radius < bx < bounds[2] + marker.radius
                and bounds[1] - marker.radius < by < bounds[3] + marker.radius
            ):
                return False
            # A label must not hide a location dot or a displaced callout's leader.
            if segment_distance(centre, marker.anchor, marker.badge) < width / 2 + size:
                return False
        self.boxes.append(bounds)
        if symbol:
            self.parts.append(
                f'<path d="M{x},{y - 6}h10 M{x + 5},{y - 11}v10" stroke="#333" stroke-width="2"/>'
            )
            x += 15
        self.parts.append(
            _text(
                x,
                y,
                value,
                size,
                fill="#333",
                font_weight=weight,
                stroke="white",
                stroke_width=4,
                paint_order="stroke",
            )
        )
        return True


def _context(cartography, view, markers, overview, monochrome, reserved):
    bundle = cartography.bundle
    bounds = view.bounds
    indices = sorted(
        cartography.index.query(box(bounds.west, bounds.south, bounds.east, bounds.north))
    )
    paths, roads, landmarks = [], {}, {}
    major = {"motorway", "trunk", "primary", "secondary", "tertiary"}
    for index in indices:
        feature = bundle.basemap[int(index)]
        geometry, tags = feature.geometry, feature.properties
        layer, name = tags["layer"], tags.get("name")
        if layer == "named_reference":
            p = geometry
            if name and name not in landmarks:
                landmarks[name] = view.pixel(Coordinates(p.y, p.x))
            continue
        highway = tags.get("highway", "")
        if overview and layer == "road" and highway not in major:
            continue
        stroke, width = "#c4c4c4", 1.1
        if layer == "road":
            if highway in major:
                stroke, width = "#a0a0a0", 2
            if name:
                old = roads.get(name)
                if old is None or geometry.length > old[0]:
                    p = geometry.interpolate(0.5, normalized=True)
                    roads[name] = (
                        geometry.length,
                        highway in major,
                        *view.pixel(Coordinates(p.y, p.x)),
                    )
        elif layer == "coastline":
            stroke, width = ("#555" if monochrome else "#4d7988"), 2.5
        elif layer == "park_outline":
            stroke, width = ("#b0b0b0" if monochrome else "#8da88d"), 1.3
        else:
            stroke, width = "#999", 1.3
        paths.append(
            f'<path d="{_path(geometry.coords, view)}" fill="none" '
            f'stroke="{stroke}" stroke-width="{width}"/>'
        )
    labels = _Labels(view, markers, reserved)
    for district in bundle.districts:
        polygons = (
            district.geometry.geoms
            if district.geometry.geom_type == "MultiPolygon"
            else (district.geometry,)
        )
        for polygon in polygons:
            for ring in (polygon.exterior, *polygon.interiors):
                paths.append(
                    f'<path d="{_path(ring.coords, view, native=True)}" fill="none" '
                    'stroke="#888" stroke-width="1.5" stroke-dasharray="9 5"/>'
                )
        for position in district.label_points:
            x, y = view.pixel(position)
            labels.add(x, y, district.name, 21, weight="bold")
    for name, (x, y) in sorted(landmarks.items()):
        labels.add(x, y, name, 18, symbol=True)
    for name, (_, _, x, y) in sorted(
        roads.items(), key=lambda item: (-item[1][1], -item[1][0], item[0])
    ):
        if len(labels.boxes) > (25 if overview else 36):
            break
        labels.add(x, y, name, 17)
    return "".join(paths + labels.parts)


def _scale_bar(view):
    metres_per_unit = ground_scale(view)
    target = metres_per_unit * 170
    power = 10 ** math.floor(math.log10(target))
    metres = max(value * power for value in (0.1, 0.2, 0.5, 1, 2, 5) if value * power <= target)
    length = metres / metres_per_unit
    label = f"{metres:g} m" if metres < 1000 else f"{metres / 1000:g} km"
    return (
        f'<path d="M735,33v9h{length:.2f}v-9" fill="none" stroke="#111" stroke-width="3"/>'
        + _text(735, 24, f"aprox. {label}", 18)
    )


def _overview_zones(layouts, view):
    """Group nearby detail frames under one locator with explicit cross-references."""
    groups = []
    for layout in layouts:
        b = layout.viewport.bounds
        centre = view.pixel(Coordinates((b.south + b.north) / 2, (b.west + b.east) / 2))
        for anchor, group in groups:
            if math.dist(centre, anchor) < 100:
                group.append(layout)
                break
        else:
            groups.append((centre, [layout]))
    zones, centres = [], []
    for index, (_, group) in enumerate(groups, start=1):
        bounds = Bounds(
            min(item.viewport.bounds.west for item in group),
            min(item.viewport.bounds.south for item in group),
            max(item.viewport.bounds.east for item in group),
            max(item.viewport.bounds.north for item in group),
        )
        first = group[0].locations[0]
        centres.append(
            first.model_copy(
                update={
                    "map_number": index,
                    "location": first.location.model_copy(
                        update={
                            "latitude": (bounds.south + bounds.north) / 2,
                            "longitude": (bounds.west + bounds.east) / 2,
                        }
                    ),
                }
            )
        )
        zones.append((f"Z{index}", bounds, tuple(item.id for item in group)))
    return zones, place_markers(tuple(centres), view, prefix="Z")


def _svg(cartography, view, layouts, detail, monochrome):
    overview = detail is None
    panel_id = "overview" if overview else detail.id
    markers = () if overview else detail.markers
    title = "Barcelona · Vista general" if overview else f"Barcelona · Detalle {panel_id}"
    subtitle = (
        "Cada zona remite a los mapas de detalle indicados abajo."
        if overview
        else "Los números coinciden con las entradas de la guía."
    )
    credits = [
        line
        for credit in cartography.bundle.attribution
        for line in textwrap.wrap(credit, width=94, break_long_words=False, break_on_hyphens=False)
    ]
    legend = (
        [
            "Punto: ubicación exacta. Z1, Z2…: zonas de los mapas de detalle.",
            "Los números de cada ubicación aparecen en los mapas de detalle.",
        ]
        if overview
        else [
            "Círculo numerado: ubicación de la guía. Punto y línea: posición exacta.",
            "Una posición compartida puede tener varios números.",
        ]
    )
    locator_rows = []
    zones, locator_markers = (), ()
    if overview:
        zones, locator_markers = _overview_zones(layouts, view)
        zone_rows = [f"{zone_id}: " + ", ".join(ids) for zone_id, _, ids in zones]
        number_rows = [
            f"{layout.id}: " + ", ".join(str(item.map_number) for item in layout.locations)
            for layout in layouts
        ]
        locator_rows = [
            *textwrap.wrap(" · ".join(zone_rows), width=92),
            *textwrap.wrap(" · ".join(number_rows), width=92),
        ]
    footer = [
        *legend,
        "Línea discontinua: límite de distrito. +: referencia geográfica.",
        *locator_rows,
        *credits,
    ]
    total_height = 925 + len(footer) * 23
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{PRINT_WIDTH_MM}mm" '
        f'height="{total_height * PRINT_WIDTH_MM / WIDTH:.2f}mm" '
        f'viewBox="0 0 {WIDTH} {total_height}" role="img" '
        f'aria-labelledby="map-{panel_id}-title map-{panel_id}-description" '
        'style="font-family: Noto Sans, sans-serif">',
        f'<title id="map-{panel_id}-title">{html.escape(title)}</title>',
        f'<desc id="map-{panel_id}-description">Mapa geográfico orientado al norte. '
        f"{html.escape(subtitle)}</desc>",
        f'<rect width="{WIDTH}" height="{total_height}" fill="white"/>',
        _text(0, 30, title, 25, font_weight="bold"),
        _text(0, 60, subtitle, 19),
        _text(940, 30, "N", 23, font_weight="bold"),
        '<path d="M980,60V15 M971,29L980,15L989,29" fill="none" stroke="#111" stroke-width="3"/>',
        _scale_bar(view),
        f'<defs><clipPath id="map-{panel_id}-clip">'
        f'<rect width="{WIDTH}" height="{HEIGHT}"/></clipPath></defs>',
        f'<g transform="translate(0 80)" clip-path="url(#map-{panel_id}-clip)">',
        _context(
            cartography, view, locator_markers if overview else markers, overview, monochrome, ()
        ),
    ]
    if overview:
        for _, b, _ in zones:
            x, y = view.pixel(Coordinates(b.north, b.west))
            right, bottom = view.pixel(Coordinates(b.south, b.east))
            parts.append(
                f'<rect x="{x:.2f}" y="{y:.2f}" width="{right - x:.2f}" '
                f'height="{bottom - y:.2f}" fill="none" stroke="#111" stroke-width="2"/>'
            )
        for layout in layouts:
            for location in layout.locations:
                px, py = view.pixel(point(location))
                parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="3.5" fill="#111"/>')
        for marker in locator_markers:
            x, y = marker.anchor
            bx, by = marker.badge
            parts.append(
                f'<line x1="{x:.3f}" y1="{y:.3f}" x2="{bx:.3f}" y2="{by:.3f}" '
                'stroke="#111" stroke-width="2"/>'
            )
            parts.append(
                f'<circle cx="{bx:.3f}" cy="{by:.3f}" r="{marker.radius}" '
                'fill="white" stroke="#111" stroke-width="2"/>'
            )
            parts.append(
                _text(bx, by + 8, f"Z{marker.number}", 22, text_anchor="middle", font_weight="bold")
            )
    else:
        by_id = {location.resource_id: location for location in detail.locations}
        # Draw leaders first, then badges, so no line passes over a number.
        for marker in markers:
            x, y = marker.anchor
            bx, by = marker.badge
            parts.append(
                f'<line x1="{x:.3f}" y1="{y:.3f}" x2="{bx:.3f}" y2="{by:.3f}" '
                'stroke="white" stroke-width="5"/>'
            )
            parts.append(
                f'<line x1="{x:.3f}" y1="{y:.3f}" x2="{bx:.3f}" y2="{by:.3f}" '
                'stroke="#111" stroke-width="2"/>'
            )
            parts.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="4" fill="#111"/>')
        for marker in markers:
            location = by_id[marker.resource_id]
            bx, by = marker.badge
            stroke = "#111" if monochrome else "#853a36"
            caption = f"{marker.number}. {location.name} · {location.location.address}"
            parts.append(
                f'<g data-map-number="{marker.number}"><title>{html.escape(caption)}</title>'
                f'<circle cx="{bx:.3f}" cy="{by:.3f}" r="{marker.radius}" '
                f'fill="white" stroke="{stroke}" stroke-width="3"/>'
            )
            parts.append(
                _text(bx, by + 8, marker.number, 22, text_anchor="middle", font_weight="bold")
                + "</g>"
            )
    parts.append('</g><rect x="1" y="81" width="998" height="798" fill="none" stroke="#777"/>')
    for index, line in enumerate(footer):
        parts.append(_text(0, 915 + index * 23, line, 17 if line in credits else 19))
    parts.append("</svg>")
    return "".join(parts)


def plan_guide_maps(
    document: GuideDocument, *, geography: GeographyBundle | None = None
) -> GuideMapPlan:
    """Check locations and required map context without drawing SVG or loading fonts."""
    if not isinstance(document, GuideDocument):
        raise TypeError("Maps require a composed GuideDocument.")
    if not document.locations:
        raise GeographyError(
            "EMPTY_MAP_SELECTION", "Supply at least one map location.", "/locations"
        )
    if len({item.resource_id for item in document.locations}) != len(document.locations) or len(
        {item.map_number for item in document.locations}
    ) != len(document.locations):
        raise GeographyError(
            "INVALID_MAP_SELECTION", "Use unique resource IDs and map numbers.", "/locations"
        )
    bundle = load_geography() if geography is None else geography
    if not bundle.basemap or not bundle.districts or not bundle.attribution:
        raise GeographyError(
            "GEOGRAPHY_ASSET_UNAVAILABLE", "Required map context or attribution is unavailable."
        )
    for index, location in enumerate(document.locations):
        try:
            bundle.validate_location(point(location), location.location.district)
        except GeographyError as error:
            issue = error.issue
            raise GeographyError(
                issue.code, issue.message, f"/locations/{index}{issue.field}"
            ) from error
    layouts = detail_layouts(document.locations, bundle.coverage)
    overview = None
    if len(layouts) > 1:
        # Include detail-frame corners, not only dots, so every overview locator is visible.
        corners = [
            Coordinates(lat, lon)
            for layout in layouts
            for lon, lat in (
                (layout.viewport.bounds.west, layout.viewport.bounds.south),
                (layout.viewport.bounds.east, layout.viewport.bounds.north),
            )
        ]
        overview = viewport_for(corners, bundle.coverage, width=WIDTH, height=HEIGHT)
        _overview_zones(layouts, overview)
    return GuideMapPlan(bundle, layouts, overview)


def render_guide_maps(
    document: GuideDocument, *, geography: GeographyBundle | None = None
) -> GuideMaps:
    """Render a complete checked atlas at its declared 180 mm minimum print width."""
    plan = plan_guide_maps(document, geography=geography)
    bundle, layouts = plan.geography, plan.layouts
    cartography = (
        _default_cartography()
        if geography is None
        else _Cartography(bundle, STRtree([feature.geometry for feature in bundle.basemap]))
    )
    panels = []
    monochrome = document.color_mode == "monochrome"
    if plan.overview is not None:
        panels.append(
            MapPanel(
                "overview",
                "overview",
                plan.overview,
                (),
                _svg(cartography, plan.overview, layouts, None, monochrome),
            )
        )
    for layout in layouts:
        panels.append(
            MapPanel(
                layout.id,
                "detail",
                layout.viewport,
                layout.markers,
                _svg(cartography, layout.viewport, layouts, layout, monochrome),
            )
        )
    references = tuple(
        sorted(
            (
                MapReference(location.resource_id, location.map_number, layout.id)
                for layout in layouts
                for location in layout.locations
            ),
            key=lambda ref: ref.map_number,
        )
    )
    return GuideMaps(tuple(panels), references, bundle.attribution)
