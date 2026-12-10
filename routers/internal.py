from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from dependencies import get_cargo_service, get_transport_vehicle_service
from exceptions import BusinessRuleError
from schemas.internal import CargoCreate, CargoCreated, DriverAvailabilityResponse
from schemas.transport_vehicle import AvailableVehicleResponse
from services.cargo_service import CargoService
from services.transport_vehicle_service import TransportVehicleService

router = APIRouter(prefix="/internal", tags=["internal"])

IDS_REQUIRED_ERROR = "Укажите companyIds или driverIds"


@router.get("/drivers/availability")
async def list_driver_availability(
    cargo_service: Annotated[CargoService, Depends(get_cargo_service)],
    company_ids: Annotated[list[str] | None, Query(alias="companyIds")] = None,
    driver_ids: Annotated[list[str] | None, Query(alias="driverIds")] = None,
) -> list[DriverAvailabilityResponse]:
    companies = _parse_ids(company_ids, "companyIds")
    drivers = _parse_ids(driver_ids, "driverIds")
    if not companies and not drivers:
        raise BusinessRuleError(IDS_REQUIRED_ERROR)
    return await cargo_service.list_driver_availability(companies, drivers)


@router.post("/cargos", status_code=status.HTTP_201_CREATED)
async def create_cargo(
    request: CargoCreate,
    cargo_service: Annotated[CargoService, Depends(get_cargo_service)],
) -> CargoCreated:
    """Create a cargo out of an order snapshot; idempotent by `orderId`."""
    return await cargo_service.create_from_order(request)


@router.get("/transport-vehicles/available")
async def list_available_vehicles(
    service: Annotated[TransportVehicleService, Depends(get_transport_vehicle_service)],
    company_ids: Annotated[list[str] | None, Query(alias="companyIds")] = None,
) -> list[AvailableVehicleResponse]:
    return await service.list_free(_parse_ids(company_ids, "companyIds"))


def _parse_ids(values: list[str] | None, parameter: str) -> list[UUID]:
    """Accept both `?ids=a,b` and repeated `?ids=a&ids=b`."""
    if not values:
        return []
    ids: list[UUID] = []
    for value in values:
        for part in value.split(","):
            candidate = part.strip()
            if not candidate:
                continue
            try:
                ids.append(UUID(candidate))
            except ValueError as exc:
                raise BusinessRuleError(
                    f"Параметр {parameter} содержит некорректный UUID"
                ) from exc
    return ids
