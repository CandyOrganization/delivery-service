from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field, StringConstraints

from schemas.cargo import CargoOrderLineResponse
from schemas.common import ApiModel

NonEmptyString = Annotated[str, StringConstraints(min_length=1, max_length=512)]


class CargoCreate(ApiModel):
    """Order snapshot sent by order-service when a cargo is created.

    A cargo is always created unassigned (`NotAssignedToLogisticCompany`);
    assignment happens later through `POST /cargo/{id}/assign-driver`.
    """

    order_id: UUID
    order_number: int | None = None
    loading_date: datetime
    unloading_date: datetime
    production_address: str | None = None
    delivery_address: NonEmptyString
    payment_type: str | None = None
    order_amount: float | None = None
    volume: float
    weight: float
    dimensions: str | None = None
    order_lines: list[CargoOrderLineResponse] = Field(default_factory=list)


class CargoCreated(ApiModel):
    cargo_id: UUID


class DriverAvailabilityResponse(ApiModel):
    driver_id: UUID
    is_available: bool
