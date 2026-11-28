"""Application factory used by Uvicorn and integration tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import FastAPI

from app.api.errors import install_error_handlers
from app.api.guides import router as guides_router
from app.api.health import router as health_router
from app.api.openapi import configure_openapi
from app.core.config import Settings
from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.models.mandatory import MandatoryPolicy
from app.services.prerequisites import GuideInputLimits

if TYPE_CHECKING:
    from app.rendering.pdf import PdfGenerationLimits
    from app.rendering.template import GuideBranding


def create_app(
    settings: Settings | None = None,
    *,
    mandatory_policy: MandatoryPolicy | None = None,
    guide_branding: GuideBranding | None = None,
    pdf_limits: PdfGenerationLimits | None = None,
) -> FastAPI:
    settings = settings if settings is not None else Settings()
    app = FastAPI(
        title="Arrels Street Guide API",
        version="0.1.0",
        description=(
            "Validate canonical guide requests and download full or personalized PDFs. "
            "Excel normalization remains subsequent work."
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
    app.state.pdf_generator = None
    if guide_branding is not None or settings.guide_branding is not None or pdf_limits is not None:
        # Validation-only deployments do not import browser/template rendering.
        from app.rendering.pdf import PdfGenerationLimits
        from app.rendering.template import DEMO_BRANDING, GuideBranding
        from app.services.generation import PdfGenerator

        if guide_branding is not None and not isinstance(guide_branding, GuideBranding):
            raise TypeError("Application branding must be validated server GuideBranding.")
        if pdf_limits is not None and not isinstance(pdf_limits, PdfGenerationLimits):
            raise TypeError("Application PDF limits must be validated server PdfGenerationLimits.")
        branding = (
            guide_branding
            if guide_branding is not None
            else (DEMO_BRANDING if settings.guide_branding == "demo-v1" else None)
        )
        if app.state.mandatory_policy is not None and branding is not None:
            app.state.pdf_generator = PdfGenerator(
                policy=app.state.mandatory_policy,
                branding=branding,
                limits=pdf_limits,
                input_limits=app.state.guide_input_limits,
            )
    install_error_handlers(app)
    app.include_router(health_router)
    app.include_router(guides_router)
    configure_openapi(app)
    return app
