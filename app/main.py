"""Application factory used by Uvicorn and integration tests."""

from fastapi import FastAPI

from app.api.health import router as health_router
from app.core.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else Settings()
    app = FastAPI(
        title="Arrels Street Guide API",
        version="0.1.0",
        description=(
            "Local service scaffold. Health and API documentation are available; "
            "PDF generation and Excel normalization HTTP endpoints are not implemented yet."
        ),
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )
    app.state.settings = settings
    app.include_router(health_router)
    return app
