"""Application factory used by Uvicorn and integration tests."""

from fastapi import FastAPI

from app.api.errors import install_error_handlers
from app.api.guides import router as guides_router
from app.api.health import router as health_router
from app.api.openapi import configure_openapi
from app.core.config import Settings
from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.models.mandatory import MandatoryPolicy
from app.services.prerequisites import GuideInputLimits


def create_app(
    settings: Settings | None = None, *, mandatory_policy: MandatoryPolicy | None = None
) -> FastAPI:
    settings = settings if settings is not None else Settings()
    app = FastAPI(
        title="Arrels Street Guide API",
        version="0.1.0",
        description=(
            "Validate canonical guide requests without rendering. "
            "PDF download and Excel normalization endpoints remain subsequent work."
        ),
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )
    app.state.settings = settings
    if mandatory_policy is not None and not isinstance(mandatory_policy, MandatoryPolicy):
        raise TypeError("Application policy must be a validated server MandatoryPolicy.")
    app.state.mandatory_policy = (
        mandatory_policy
        if mandatory_policy is not None
        else (DEMO_MANDATORY_POLICY if settings.mandatory_policy == "demo-v1" else None)
    )
    app.state.guide_input_limits = GuideInputLimits(
        max_resources=settings.max_resources, max_services=settings.max_services
    )
    install_error_handlers(app)
    app.include_router(health_router)
    app.include_router(guides_router)
    configure_openapi(app)
    return app
