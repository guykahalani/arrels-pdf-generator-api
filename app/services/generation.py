"""Canonical request → public composition → bounded binary PDF operation."""

import threading
from collections.abc import Callable
from datetime import datetime

from app.models.mandatory import MandatoryPolicy
from app.rendering.pdf import IsolatedPdfRenderer, PdfGenerationLimits
from app.rendering.template import GuideBranding
from app.services.errors import GuideGenerationError, generation_error
from app.services.prerequisites import (
    GuideInputLimits,
    canonical_location_issues,
    prepare_guide_request,
)


class PdfGenerator:
    """Share one instance per serving process; callers may use separate threads.

    No waiting queue, default dataset, implicit demonstration policy or output storage.
    HTTP callers use a threadpool route with one generator per application instance.
    """

    def __init__(
        self,
        *,
        policy: MandatoryPolicy,
        branding: GuideBranding,
        limits: PdfGenerationLimits | None = None,
        clock: Callable[[], datetime] | None = None,
        input_limits: GuideInputLimits | None = None,
    ):
        if not isinstance(policy, MandatoryPolicy) or not isinstance(branding, GuideBranding):
            raise TypeError("PDF generation needs explicit validated server policy and branding.")
        self.policy, self.branding, self.clock = policy, branding, clock
        self.input_limits = input_limits if input_limits is not None else GuideInputLimits()
        if not isinstance(self.input_limits, GuideInputLimits):
            raise TypeError("Guide input limits must be validated server configuration.")
        self.limits = limits if limits is not None else PdfGenerationLimits()
        if not isinstance(self.limits, PdfGenerationLimits):
            raise TypeError("PDF generation limits must be validated server configuration.")
        if clock is not None and not callable(clock):
            raise TypeError("The generation clock must be callable.")
        self._slots = threading.BoundedSemaphore(self.limits.max_concurrent)
        self._renderer = IsolatedPdfRenderer(self.limits)

    def generate(self, payload: object) -> bytes:
        if not self._slots.acquire(blocking=False):
            raise generation_error("PDF_CAPACITY_EXCEEDED")
        try:
            prepared = prepare_guide_request(
                payload, policy=self.policy, limits=self.input_limits, clock=self.clock
            )
            request, document = prepared.request, prepared.document
            try:
                return self._renderer.render(document, self.branding)
            except GuideGenerationError as error:
                # Convert composition-location pointers back to canonical request indices.
                canonical_location_issues(error, document, request)
                raise
        except GuideGenerationError:
            raise
        except Exception:
            raise generation_error("PDF_RENDER_FAILED") from None
        finally:
            self._slots.release()
