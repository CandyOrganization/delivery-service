from uuid import UUID

from schemas.common import ApiModel


class VehicleBrandResponse(ApiModel):
    id: UUID
    name: str


class VehicleModelResponse(ApiModel):
    id: UUID
    name: str
    brand_id: UUID
    brand_name: str


class TransportVehicleCreate(ApiModel):
    registration_number: str
    capacity: float
    employee_id: UUID
    model_id: UUID
    driver_id: UUID | None = None


class TransportVehicleResponse(ApiModel):
    id: UUID
    registration_number: str
    capacity: float
    employee_id: UUID
    driver_name: str
    brand_name: str
    model_name: str
    display_name: str
    is_available: bool


class AvailableVehicleResponse(ApiModel):
    """Vehicle as other services see it: own columns only, no user-service data."""

    id: UUID
    registration_number: str
    capacity: float
    employee_id: UUID
    company_id: UUID
    brand_name: str
    model_name: str
    display_name: str
