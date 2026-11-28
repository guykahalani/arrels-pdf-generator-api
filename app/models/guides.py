"""Generation request contract shared by future validation and PDF endpoints."""

from typing import Literal, Self

from pydantic import Field, ValidationError, model_validator

from app.models.base import ContractModel
from app.models.dataset import GuideDataset, duplicate_errors
from app.models.taxonomy import District, ServiceCategory, ServiceType


class GuideFilters(ContractModel):
    categories: list[ServiceCategory] = Field(default_factory=list)
    service_types: list[ServiceType] = Field(default_factory=list)
    districts: list[District] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_unique_filters(self) -> Self:
        errors = []
        for field, values in (
            ("categories", self.categories),
            ("serviceTypes", self.service_types),
            ("districts", self.districts),
        ):
            errors.extend(duplicate_errors(values, field))
        if errors:
            raise ValidationError.from_exception_data(type(self).__name__, errors)
        return self


class GuideOptions(ContractModel):
    language: Literal["es"] = "es"
    page_size: Literal["A4"] = "A4"
    color_mode: Literal["color", "monochrome"] = "color"


class GenerateGuideRequest(ContractModel):
    dataset: GuideDataset
    filters: GuideFilters = Field(default_factory=GuideFilters)
    options: GuideOptions = Field(default_factory=GuideOptions)
