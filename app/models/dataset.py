"""Canonical dataset; schema validity alone does not grant publication eligibility."""

from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    AnyHttpUrl,
    AwareDatetime,
    EmailStr,
    Field,
    TypeAdapter,
    model_validator,
)
from pydantic import ValidationError as PydanticValidationError
from pydantic_core import InitErrorDetails, PydanticCustomError

from app.models.base import ContractModel, Text
from app.models.taxonomy import (
    TYPES_BY_CATEGORY,
    District,
    PublicationStatus,
    ServiceCategory,
    ServiceType,
)

_http_url = TypeAdapter(AnyHttpUrl)
_email = TypeAdapter(EmailStr)
_timestamp = TypeAdapter(AwareDatetime)


def validate_url(value: str) -> str:
    try:
        if (
            not value.lower().startswith(("http://", "https://"))
            or "\\" in value
            or any(character.isspace() or ord(character) < 32 for character in value)
        ):
            raise ValueError
        parsed = _http_url.validate_python(value)
        if parsed.username is not None or parsed.password is not None:
            raise ValueError
    except ValueError:
        raise PydanticCustomError(
            "invalid_http_url", "Supply an HTTP(S) URL without credentials."
        ) from None
    return value


def validate_email(value: str) -> str:
    try:
        if value != value.strip() or "<" in value or ">" in value:
            raise ValueError
        _email.validate_python(value)
    except ValueError:
        raise PydanticCustomError("invalid_email", "Supply a valid email address.") from None
    return value


def validate_timestamp(value: str) -> str:
    try:
        _timestamp.validate_python(value)
    except PydanticValidationError:
        raise PydanticCustomError(
            "invalid_timestamp", "Supply a valid timezone-aware timestamp."
        ) from None
    return value


HttpUrl = Annotated[Text, AfterValidator(validate_url), Field(json_schema_extra={"format": "uri"})]
Email = Annotated[
    Text, AfterValidator(validate_email), Field(json_schema_extra={"format": "email"})
]
Timestamp = Annotated[
    Text,
    Field(
        pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$",
        json_schema_extra={"format": "date-time"},
    ),
    AfterValidator(validate_timestamp),
]
Latitude = Annotated[float, Field(ge=-90, le=90)]
Longitude = Annotated[float, Field(ge=-180, le=180)]


def duplicate_errors(values: list[str], field: str, child_field: str | None = None):
    seen = set()
    errors: list[InitErrorDetails] = []
    for index, value in enumerate(values):
        if value in seen:
            loc = (field, index) + ((child_field,) if child_field else ())
            errors.append(
                InitErrorDetails(
                    type=PydanticCustomError(
                        "duplicate_value", "Use a unique value in this scope."
                    ),
                    loc=loc,
                    input=None,
                )
            )
        seen.add(value)
    return errors


class Location(ContractModel):
    address: Text
    district: District
    latitude: Latitude
    longitude: Longitude
    directions: Text | None = None
    google_maps_url: HttpUrl | None = None


class PublicContact(ContractModel):
    phone: Text | None = None
    email: Email | None = None
    website: HttpUrl | None = None


class Appointment(ContractModel):
    required: bool | None
    instructions: Text | None = None


class Women(ContractModel):
    dedicated_service: bool | None
    details: Text | None = None
    schedule: Text | None = None


class Pets(ContractModel):
    allowed: bool | None
    details: Text | None = None
    schedule: Text | None = None


class Service(ContractModel):
    id: Text
    category: ServiceCategory
    types: list[ServiceType]
    name: Text | None = None
    schedule: Text
    access_conditions: Text | None = None
    observations: Text | None = None
    direct_access: bool | None
    active: bool
    publication_status: PublicationStatus
    appointment: Appointment | None = None
    women: Women | None = None
    pets: Pets | None = None

    @model_validator(mode="after")
    def validate_types(self) -> Self:
        errors = duplicate_errors(self.types, "types")
        for index, service_type in enumerate(self.types):
            if service_type not in TYPES_BY_CATEGORY[self.category]:
                errors.append(
                    InitErrorDetails(
                        type=PydanticCustomError(
                            "type_category_mismatch",
                            "Choose a type belonging to the service category.",
                        ),
                        loc=("types", index),
                        input=None,
                    )
                )
        if errors:
            raise PydanticValidationError.from_exception_data(type(self).__name__, errors)
        return self


class Resource(ContractModel):
    id: Text
    organization_id: Text | None = None
    name: Text
    location: Location
    public_contact: PublicContact | None = None
    active: bool
    publication_status: PublicationStatus
    services: Annotated[list[Service], Field(min_length=1)]

    @model_validator(mode="after")
    def validate_service_ids(self) -> Self:
        errors = duplicate_errors([service.id for service in self.services], "services", "id")
        if errors:
            raise PydanticValidationError.from_exception_data(type(self).__name__, errors)
        return self


class GuideDataset(ContractModel):
    schema_version: Literal["1.0"]
    language: Literal["ca", "es"]
    source_updated_at: Timestamp | None = None
    resources: list[Resource]

    @model_validator(mode="after")
    def validate_resource_ids(self) -> Self:
        errors = duplicate_errors([resource.id for resource in self.resources], "resources", "id")
        if errors:
            raise PydanticValidationError.from_exception_data(type(self).__name__, errors)
        return self
