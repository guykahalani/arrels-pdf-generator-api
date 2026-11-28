"""Deterministic public document composition without rendering or source adapters."""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import get_args
from zoneinfo import ZoneInfo

from app.domain.filtering import GuideSelection
from app.domain.labels import CATEGORY_LABELS, DISTRICT_LABELS, TYPE_LABELS
from app.models.document import (
    DocumentEntry,
    DocumentSection,
    GuideDocument,
    MapLocation,
    SelectionLabel,
    SelectionSummary,
)
from app.models.guides import GuideFilters, GuideOptions
from app.models.taxonomy import District, ServiceCategory, ServiceType

MADRID = ZoneInfo("Europe/Madrid")
NO_MATCHES_NOTICE = (
    "No se han encontrado servicios que coincidan con la selección en el conjunto "
    "de datos publicado facilitado. Se incluyen los Servicios Sociales elegibles."
)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _summary(filters: GuideFilters) -> SelectionSummary:
    categories = tuple(
        SelectionLabel(id=value, label=CATEGORY_LABELS[value])
        for value in get_args(ServiceCategory)
        if value in filters.categories
    )
    types = tuple(
        SelectionLabel(id=value, label=TYPE_LABELS[value])
        for value in get_args(ServiceType)
        if value in filters.service_types
    )
    districts = tuple(
        SelectionLabel(id=value, label=DISTRICT_LABELS[value])
        for value in get_args(District)
        if value in filters.districts
    )
    full = not categories and not types and not districts
    services_text = " o ".join(item.label for item in (*categories, *types)) or "sin restricción"
    districts_text = " o ".join(item.label for item in districts) or "sin restricción"
    text = (
        "Guía completa del conjunto de datos publicado facilitado."
        if full
        else f"Guía personalizada. Servicios: {services_text}. Distritos: {districts_text}. "
        "Se incluyen los Servicios Sociales elegibles con independencia de los filtros."
    )
    return SelectionSummary(
        mode="full" if full else "personalized",
        categories=categories,
        serviceTypes=types,
        districts=districts,
        text=text,
    )


def compose_guide(
    selection: GuideSelection,
    filters: GuideFilters,
    options: GuideOptions,
    *,
    clock: Callable[[], datetime] = _utc_now,
) -> GuideDocument:
    """Compose a validated selection using its original request filters/options.

    Canonical resource IDs identify physical locations. Distinct IDs are never
    merged by organization, name, address, proximity, or coincident coordinates.
    Numbers are contiguous per document, sorted by opaque case-sensitive ID.
    """
    if not isinstance(selection, GuideSelection):
        raise TypeError("Composition requires a validated GuideSelection.")
    if not isinstance(filters, GuideFilters) or not isinstance(options, GuideOptions):
        raise TypeError("Composition requires validated GuideFilters and GuideOptions.")
    instant = clock()
    if not isinstance(instant, datetime) or instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("The generation clock must return a timezone-aware datetime.")
    generated_at = instant.astimezone(MADRID)
    resources = sorted(selection.data.resources, key=lambda resource: resource.id)
    numbers = {resource.id: index for index, resource in enumerate(resources, start=1)}
    locations = tuple(
        MapLocation(
            resourceId=resource.id,
            mapNumber=numbers[resource.id],
            name=resource.name,
            location=resource.location,
        )
        for resource in resources
    )
    sections = []
    for category in get_args(ServiceCategory):
        entries = []
        for resource in resources:
            services = tuple(
                sorted(
                    (service for service in resource.services if service.category == category),
                    key=lambda service: service.id,
                )
            )
            if services:
                entries.append(
                    DocumentEntry(
                        resourceId=resource.id,
                        mapNumber=numbers[resource.id],
                        name=resource.name,
                        location=resource.location,
                        publicContact=resource.public_contact,
                        services=services,
                    )
                )
        if entries:
            sections.append(
                DocumentSection(
                    category=category, title=CATEGORY_LABELS[category], entries=tuple(entries)
                )
            )
    return GuideDocument(
        generatedAt=generated_at,
        generationDate=generated_at.date(),
        generationDateLabel=generated_at.strftime("%d/%m/%Y"),
        sourceUpdatedAt=selection.data.source_updated_at,
        contentLanguage=selection.data.language,
        language=options.language,
        pageSize=options.page_size,
        colorMode=options.color_mode,
        summary=_summary(filters),
        noMatchesNotice=NO_MATCHES_NOTICE if selection.no_ordinary_matches else None,
        locations=locations,
        sections=tuple(sections),
    )
