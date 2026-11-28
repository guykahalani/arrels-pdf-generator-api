"""Process liveness; rendering readiness is outside this endpoint's scope."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


@router.get("/health", response_model=HealthResponse, tags=["health"])
async def health() -> HealthResponse:
    """Confirm the API process can respond, without checking external dependencies."""
    return HealthResponse()
