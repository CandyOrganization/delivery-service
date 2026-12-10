from schemas.common import ApiModel


class FreeTransportRowResponse(ApiModel):
    """Driver and city are resolved through user-service, never through a join."""

    driver: str
    vehicle: str
    license_plate: str
    city: str
    available_since: str
