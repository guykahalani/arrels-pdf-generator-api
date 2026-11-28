"""Immutable public document facts shared by future templates and maps."""

from datetime import date
from typing import Annotated, Literal

from pydantic import AwareDatetime, Field

from app.models.base import Text
from app.models.dataset import Timestamp
from app.models.public import PublicContact, PublicLocation, PublicModel, PublicService
from app.models.taxonomy import ServiceCategory

MapNumber = Annotated[int, Field(ge=1)]


class SelectionLabel(PublicModel):
    id: Text
    label: Text


class SelectionSummary(PublicModel):
    mode: Literal["full", "personalized"]
    categories: tuple[SelectionLabel, ...]
    service_types: tuple[SelectionLabel, ...]
    districts: tuple[SelectionLabel, ...]
    text: Text


class MapLocation(PublicModel):
    resource_id: Text
    map_number: MapNumber
    name: Text
    location: PublicLocation


class DocumentEntry(PublicModel):
    resource_id: Text
    map_number: MapNumber
    name: Text
    location: PublicLocation
    public_contact: PublicContact | None = None
    services: tuple[PublicService, ...]


class DocumentSection(PublicModel):
    category: ServiceCategory
    title: Text
    entries: tuple[DocumentEntry, ...]


class GuideDocument(PublicModel):
    generated_at: AwareDatetime
    generation_date: date
    generation_date_label: Text
    source_updated_at: Timestamp | None = None
    content_language: Literal["ca", "es"]
    language: Literal["es"]
    page_size: Literal["A4"]
    color_mode: Literal["color", "monochrome"]
    summary: SelectionSummary
    no_matches_notice: Text | None = None
    locations: tuple[MapLocation, ...]
    sections: tuple[DocumentSection, ...]
