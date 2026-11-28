"""Explicit fictional policy for demonstration callers; no production fallback."""

from app.models.mandatory import MandatoryPair, MandatoryPolicy

DEMO_MANDATORY_POLICY = MandatoryPolicy(
    policyId="demo-v1",
    requiredPairs=(
        MandatoryPair(resourceId="demo-sis", serviceId="social-sis"),
        MandatoryPair(resourceId="demo-saier", serviceId="social-saier"),
        MandatoryPair(resourceId="demo-cuesb", serviceId="social-cuesb"),
    ),
    requiredResourceFields=(
        "name",
        "location.address",
        "location.district",
        "location.latitude",
        "location.longitude",
    ),
    requiredServiceFields=("schedule", "accessConditions"),
)
