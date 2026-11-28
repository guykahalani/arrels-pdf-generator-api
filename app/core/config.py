"""Validated local settings loaded when an application instance is created."""

from typing import Literal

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
