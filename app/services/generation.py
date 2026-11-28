"""Canonical request → public composition → bounded binary PDF operation."""

import threading
from collections.abc import Callable
from datetime import datetime

from app.domain.composition import compose_guide
from app.domain.filtering import select_guide_data
from app.domain.mandatory import MissingSocialServices
from app.domain.validation import InvalidGuideRequest, validate_generation_request
from app.models.mandatory import MandatoryPolicy
from app.rendering.pdf import IsolatedPdfRenderer, PdfGenerationLimits
from app.rendering.template import GuideBranding
from app.services.errors import GenerationErrorKind, GuideGenerationError, generation_error


class PdfGenerator:
    """Share one instance per serving process; callers may use separate threads.

    No waiting queue, default dataset, implicit demonstration policy or output storage.
    HTTP callers will use a synchronous/threadpool route in the subsequent API task.
    """

    def __init__(
        self,
        *,
        policy: MandatoryPolicy,
        branding: GuideBranding,
        limits: PdfGenerationLimits | None = None,
        clock: Callable[[], datetime] | None = None,
    ):
        if not isinstance(policy, MandatoryPolicy) or not isinstance(branding, GuideBranding):
            raise TypeError("PDF generation needs explicit validated server policy and branding.")
        self.policy, self.branding, self.clock = policy, branding, clock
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
            try:
                request = validate_generation_request(payload)
                selection = select_guide_data(request.dataset, request.filters, self.policy)
            except (InvalidGuideRequest, MissingSocialServices) as error:
                raise GuideGenerationError(
                    GenerationErrorKind.INVALID_INPUT, error.response
                ) from None
            clock = {"clock": self.clock} if self.clock is not None else {}
            document = compose_guide(selection, request.filters, request.options, **clock)
            try:
                return self._renderer.render(document, self.branding)
            except GuideGenerationError as error:
                # Convert composition-location pointers back to canonical request indices.
                resources = {item.id: i for i, item in enumerate(request.dataset.resources)}
                for issue in error.response.error.issues:
                    parts = issue.field.split("/")
                    if len(parts) > 2 and parts[1] == "locations" and parts[2].isdigit():
                        index = int(parts[2])
                        if index < len(document.locations):
                            resource = resources[document.locations[index].resource_id]
                            issue.field = f"/dataset/resources/{resource}" + "/".join(
                                ["", *parts[3:]]
                            )
                raise
        except GuideGenerationError:
            raise
        except Exception:
            raise generation_error("PDF_RENDER_FAILED") from None
        finally:
            self._slots.release()
