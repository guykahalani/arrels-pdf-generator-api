"""Validated local settings loaded when an application instance is created."""

from typing import Annotated, Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ARRELS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Production mode requires publication policy and access controls in later tasks.
    environment: Literal["development", "test"] = "development"
    docs_enabled: bool = True
    mandatory_policy: Literal["demo-v1"] | None = None
    guide_branding: Literal["demo-v1"] | None = None
    max_request_bytes: Annotated[int, Field(ge=1)] = 2_000_000
    max_resources: Annotated[int, Field(ge=1)] = 200
    max_services: Annotated[int, Field(ge=1)] = 1000
