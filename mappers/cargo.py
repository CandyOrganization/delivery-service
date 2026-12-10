from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from models.cargo import Cargo
from models.cargo_change_history import CargoChangeHistory
from models.enums import CargoStatus
from models.transport_vehicle import TransportVehicle
from mappers.transport_vehicle import format_vehicle_label
from schemas.cargo import CargoListResponse, CargoOrderLineResponse, CargoResponse
from schemas.internal import CargoCreate
from schemas.upstream import DriverProfileSnapshot


def cargo_from_create(request: CargoCreate, cargo_id: UUID, now: datetime) -> Cargo:
    """Build a new unassigned cargo out of an order snapshot."""
    return Cargo(
        id=cargo_id,
        order_id=request.order_id,
        order_number=request.order_number,
        loading_date=request.loading_date,
        unloading_date=request.unloading_date,
        production_address=request.production_address,
        delivery_address=request.delivery_address,
        payment_type=request.payment_type,
        order_amount=_optional_decimal(request.order_amount),
        volume=_decimal(request.volume),
        weight=_decimal(request.weight),
        dimensions=request.dimensions,
        status=CargoStatus.NOT_ASSIGNED_TO_LOGISTIC_COMPANY,
        order_lines=[line.model_dump(mode="json") for line in request.order_lines],
        created_at=now,
        updated_at=now,
    )


def apply_driver_assignment(
    cargo: Cargo,
    driver: DriverProfileSnapshot,
    vehicle: TransportVehicle,
    company_id: UUID,
    now: datetime,
) -> None:
    """Write driver and vehicle snapshots onto an already loaded cargo."""
    cargo.logistic_company_id = company_id
    cargo.driver_id = driver.user_id
    cargo.driver_name = driver.full_name
    cargo.employee_id = driver.employee_id
    cargo.transport_vehicle_id = vehicle.id
    cargo.vehicle_display_name = vehicle_display_name(vehicle)
    cargo.license_plate = vehicle.registration_number
    cargo.status = CargoStatus.AWAITING_TRANSPORTATION
    cargo.updated_at = now


def vehicle_display_name(vehicle: TransportVehicle) -> str:
    return format_vehicle_label(vehicle.model.brand.name, vehicle.model.name)


def to_history(
    cargo_id: UUID,
    status: CargoStatus,
    now: datetime,
) -> CargoChangeHistory:
    return CargoChangeHistory(cargo_id=cargo_id, cargo_status=status, change_time=now)


def to_cargo_response(cargo: Cargo) -> CargoResponse:
    return CargoResponse(
        id=cargo.id,
        order_id=cargo.order_id,
        order_number=cargo.order_number,
        loading_date=cargo.loading_date,
        unloading_date=cargo.unloading_date,
        production_address=cargo.production_address,
        delivery_address=cargo.delivery_address,
        payment_type=cargo.payment_type,
        order_amount=_optional_float(cargo.order_amount),
        volume=_float(cargo.volume),
        weight=_float(cargo.weight),
        dimensions=cargo.dimensions,
        status=CargoStatus(cargo.status),
        driver_id=cargo.driver_id,
        driver_name=cargo.driver_name,
        transport_vehicle_id=cargo.transport_vehicle_id,
        vehicle_display_name=cargo.vehicle_display_name,
        license_plate=cargo.license_plate,
        order_lines=[
            CargoOrderLineResponse.model_validate(line)
            for line in _order_lines(cargo.order_lines)
        ],
    )


def to_cargo_list(
    cargos: list[Cargo],
    total_count: int,
    page: int,
    page_size: int,
) -> CargoListResponse:
    total_pages = -(-total_count // page_size) if total_count else 0
    return CargoListResponse(
        result=[to_cargo_response(cargo) for cargo in cargos],
        total_count=total_count,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def _order_lines(raw: object) -> list[dict[str, Any]]:
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, dict)]


def _decimal(value: float) -> Decimal:
    return Decimal(str(value))


def _optional_decimal(value: float | None) -> Decimal | None:
    return None if value is None else Decimal(str(value))


def _float(value: Decimal) -> float:
    return float(value)


def _optional_float(value: Decimal | None) -> float | None:
    return None if value is None else float(value)
