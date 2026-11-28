"""Pure publication eligibility and explicit public-field projection.

Publication assertions must come from a trusted upstream workflow. This module
does not grant approval, inspect raw submissions, or infer access from free text.
"""

from app.models.dataset import GuideDataset, Resource, Service
from app.models.public import (
    PublicAppointment,
    PublicContact,
    PublicGuideData,
    PublicLocation,
    PublicPets,
    PublicResource,
    PublicService,
    PublicWomen,
)


def is_resource_eligible(resource: Resource) -> bool:
    return resource.active is True and resource.publication_status == "published"


def is_service_eligible(service: Service) -> bool:
    return (
        service.active is True
        and service.publication_status == "published"
        and service.direct_access is True
    )


def _public_service(service: Service) -> PublicService:
    # Explicit constructors also protect nested objects from future source fields.
    return PublicService(
        id=service.id,
        category=service.category,
        types=tuple(service.types),
        name=service.name,
        schedule=service.schedule,
        accessConditions=service.access_conditions,
        observations=service.observations,
        appointment=PublicAppointment(
            required=service.appointment.required,
            instructions=service.appointment.instructions,
        )
        if service.appointment is not None
        else None,
        women=PublicWomen(
            dedicatedService=service.women.dedicated_service,
            details=service.women.details,
            schedule=service.women.schedule,
        )
        if service.women is not None
        else None,
        pets=PublicPets(
            allowed=service.pets.allowed,
            details=service.pets.details,
            schedule=service.pets.schedule,
        )
        if service.pets is not None
        else None,
    )


def eligible_guide_data(dataset: GuideDataset) -> PublicGuideData:
    """Return only eligible public facts, preserving source order and approved wording.

    Input must already satisfy the canonical schema. Mandatory-set validation,
    service/district filtering, geography and composition remain separate steps.
    """
    if not isinstance(dataset, GuideDataset):
        raise TypeError("Eligibility requires a validated canonical GuideDataset.")
    resources = []
    for resource in dataset.resources:
        if not is_resource_eligible(resource):
            continue
        services = tuple(
            _public_service(service)
            for service in resource.services
            if is_service_eligible(service)
        )
        if not services:
            continue
        resources.append(
            PublicResource(
                id=resource.id,
                name=resource.name,
                location=PublicLocation(
                    address=resource.location.address,
                    district=resource.location.district,
                    latitude=resource.location.latitude,
                    longitude=resource.location.longitude,
                    directions=resource.location.directions,
                    googleMapsUrl=resource.location.google_maps_url,
                ),
                publicContact=PublicContact(
                    phone=resource.public_contact.phone,
                    email=resource.public_contact.email,
                    website=resource.public_contact.website,
                )
                if resource.public_contact is not None
                else None,
                services=services,
            )
        )
    return PublicGuideData(
        language=dataset.language,
        sourceUpdatedAt=dataset.source_updated_at,
        resources=tuple(resources),
    )
