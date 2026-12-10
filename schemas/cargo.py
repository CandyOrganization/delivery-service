from datetime import datetime
from uuid import UUID

from pydantic import Field

from models.enums import CargoStatus
from schemas.common import ApiModel


class CargoOrderLineResponse(ApiModel):
    """One order position, stored on the cargo as a jsonb snapshot."""

    product_name: str
    quantity_of_units: int
    formatted_quantity: str
    product_price: float


class CargoResponse(ApiModel):
    id: UUID
    order_id: UUID | None
    order_number: int | None
    loading_date: datetime
    unloading_date: datetime
    production_address: str | None
    delivery_address: str
    payment_type: str | None
    order_amount: float | None
    volume: float
    weight: float
    dimensions: str | None
    status: CargoStatus
    driver_id: UUID | None
    driver_name: str | None
    transport_vehicle_id: UUID | None
    vehicle_display_name: str | None
    license_plate: str | None
    order_lines: list[CargoOrderLineResponse] = Field(default_factory=list)


class CargoListResponse(ApiModel):
    result: list[CargoResponse] = Field(default_factory=list)
    total_count: int = 0
    page: int = 1
    page_size: int = 20
    total_pages: int = 0


class AssignDriverRequest(ApiModel):
    driver_id: UUID | None = None
    transport_vehicle_id: UUID | None = None
    comment: str | None = None


class AssignDriverResponse(ApiModel):
    """Result of an assignment.

    The assignment itself is committed even when order-service cannot be
    reached; `order_synced` and `warning` then tell the caller what is missing.
    """

    order_synced: bool
    warning: str | None = None
