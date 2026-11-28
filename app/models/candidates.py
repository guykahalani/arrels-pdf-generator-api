"""Incomplete normalization output, never a grant of publication approval."""

from typing import Annotated, Literal

from pydantic import Field

from app.models.base import ContractModel, Text
from app.models.dataset import Appointment, HttpUrl, Latitude, Longitude, Pets, Timestamp, Women
from app.models.diagnostics import Diagnostic
from app.models.taxonomy import District, ServiceCategory, ServiceType

CandidateStatus = Literal["draft", "pending_review"]


class CandidateLocation(ContractModel):
    address: Text | None = None
    district: District | None = None
    latitude: Latitude | None = None
    longitude: Longitude | None = None
    directions: Text | None = None
    google_maps_url: HttpUrl | None = None
    # Uncertain source links belong in restricted diagnostics, not candidate public fields.


class CandidateService(ContractModel):
    id: Text | None = None
    category: ServiceCategory | None = None
    types: list[ServiceType] | None = None
    name: Text | None = None
    schedule: Text | None = None
    access_conditions: Text | None = None
    observations: Text | None = None
    direct_access: bool | None = None
    active: bool | None = None
    publication_status: CandidateStatus | None = None
    appointment: Appointment | None = None
    women: Women | None = None
    pets: Pets | None = None


class CandidateResource(ContractModel):
    source_row: Annotated[int, Field(ge=2)]
    id: Text | None = None
    organization_id: Text | None = None
    name: Text | None = None
    location: CandidateLocation = Field(default_factory=CandidateLocation)
    active: bool | None = None
    publication_status: CandidateStatus | None = None
    services: list[CandidateService] = Field(default_factory=list)


class CandidateDataset(ContractModel):
    schema_version: Literal["1.0"] = "1.0"
    language: Literal["ca", "es"]
    source_updated_at: Timestamp | None = None
    resources: list[CandidateResource]


class NormalizationResponse(ContractModel):
    kind: Literal["normalization_candidates"] = "normalization_candidates"
    dataset: CandidateDataset
    issues: list[Diagnostic] = Field(default_factory=list)
