"""Explicit public-field projection for later filtering and document composition.

These internal models are not an HTTP contract or a complete render-ready guide.
Do not inherit from canonical resource/service models: new source fields must not
become public output without an explicit decision here and in the projection.
"""

from typing import Literal

from pydantic import ConfigDict

from app.models.base import ContractModel, Text
from app.models.dataset import Email, HttpUrl, Latitude, Longitude, Timestamp
from app.models.taxonomy import District, ServiceCategory, ServiceType


class PublicModel(ContractModel):
    model_config = ConfigDict(frozen=True)


class PublicLocation(PublicModel):
    address: Text
    district: District
    latitude: Latitude
    longitude: Longitude
    directions: Text | None = None
    google_maps_url: HttpUrl | None = None


class PublicContact(PublicModel):
    phone: Text | None = None
    email: Email | None = None
    website: HttpUrl | None = None


class PublicAppointment(PublicModel):
    required: bool | None
    instructions: Text | None = None


class PublicWomen(PublicModel):
    dedicated_service: bool | None
    details: Text | None = None
    schedule: Text | None = None


class PublicPets(PublicModel):
    allowed: bool | None
    details: Text | None = None
    schedule: Text | None = None


class PublicService(PublicModel):
    id: Text
    category: ServiceCategory
    types: tuple[ServiceType, ...]
    name: Text | None = None
    schedule: Text
    access_conditions: Text | None = None
    observations: Text | None = None
    appointment: PublicAppointment | None = None
    women: PublicWomen | None = None
    pets: PublicPets | None = None


class PublicResource(PublicModel):
    id: Text
    name: Text
    location: PublicLocation
    public_contact: PublicContact | None = None
    services: tuple[PublicService, ...]


class PublicGuideData(PublicModel):
    language: Literal["ca", "es"]
    source_updated_at: Timestamp | None = None
    resources: tuple[PublicResource, ...]
