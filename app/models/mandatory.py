"""Internal server-owned mandatory-set configuration; never a request option."""

from typing import Annotated, Literal, Self

from pydantic import ConfigDict, Field, model_validator

from app.models.base import ContractModel, Text

ResourceField = Literal[
    "name", "location.address", "location.district", "location.latitude", "location.longitude"
]
ServiceField = Literal["schedule", "accessConditions"]


class MandatoryPair(ContractModel):
    model_config = ConfigDict(frozen=True)

    resource_id: Text
    service_id: Text


class MandatoryPolicy(ContractModel):
    model_config = ConfigDict(frozen=True)

    policy_id: Text
    required_pairs: Annotated[tuple[MandatoryPair, ...], Field(min_length=1)]
    required_resource_fields: Annotated[tuple[ResourceField, ...], Field(min_length=1)]
    required_service_fields: Annotated[tuple[ServiceField, ...], Field(min_length=1)]

    @model_validator(mode="after")
    def unique_configuration(self) -> Self:
        for values in (
            self.required_pairs,
            self.required_resource_fields,
            self.required_service_fields,
        ):
            if len(set(values)) != len(values):
                raise ValueError("Mandatory policy entries must be unique.")
        return self
