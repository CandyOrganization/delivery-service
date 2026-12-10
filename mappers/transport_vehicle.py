from decimal import Decimal
from uuid import UUID

from models.transport_vehicle import TransportVehicle
from models.vehicle_brand import VehicleBrand
from models.vehicle_model import VehicleModel
from schemas.report import FreeTransportRowResponse
from schemas.transport_vehicle import (
    AvailableVehicleResponse,
    TransportVehicleCreate,
    TransportVehicleResponse,
    VehicleBrandResponse,
    VehicleModelResponse,
)


def format_vehicle_label(brand_name: str, model_name: str) -> str:
    return f"{brand_name} {model_name}"


def format_vehicle_display_name(
    brand_name: str,
    model_name: str,
    registration_number: str,
) -> str:
    return f"{format_vehicle_label(brand_name, model_name)} · {registration_number}"


def to_transport_vehicle(
    request: TransportVehicleCreate,
    vehicle_id: UUID,
    employee_id: UUID,
    company_id: UUID,
) -> TransportVehicle:
    return TransportVehicle(
        id=vehicle_id,
        registration_number=request.registration_number.strip(),
        capacity=Decimal(str(request.capacity)),
        employee_id=employee_id,
        model_id=request.model_id,
        company_id=company_id,
    )


def to_brand_response(brand: VehicleBrand) -> VehicleBrandResponse:
    return VehicleBrandResponse(id=brand.id, name=brand.name)


def to_model_response(model: VehicleModel) -> VehicleModelResponse:
    return VehicleModelResponse(
        id=model.id,
        name=model.name,
        brand_id=model.brand_id,
        brand_name=model.brand.name,
    )


def to_vehicle_response(
    vehicle: TransportVehicle,
    driver_name: str,
    is_available: bool = True,
) -> TransportVehicleResponse:
    brand_name = vehicle.model.brand.name
    model_name = vehicle.model.name
    return TransportVehicleResponse(
        id=vehicle.id,
        registration_number=vehicle.registration_number,
        capacity=float(vehicle.capacity),
        employee_id=vehicle.employee_id,
        driver_name=driver_name,
        brand_name=brand_name,
        model_name=model_name,
        display_name=format_vehicle_display_name(
            brand_name,
            model_name,
            vehicle.registration_number,
        ),
        is_available=is_available,
    )


def to_available_vehicle_response(
    vehicle: TransportVehicle,
) -> AvailableVehicleResponse:
    brand_name = vehicle.model.brand.name
    model_name = vehicle.model.name
    return AvailableVehicleResponse(
        id=vehicle.id,
        registration_number=vehicle.registration_number,
        capacity=float(vehicle.capacity),
        employee_id=vehicle.employee_id,
        company_id=vehicle.company_id,
        brand_name=brand_name,
        model_name=model_name,
        display_name=f"{brand_name} {model_name} · {vehicle.registration_number}",
    )


def to_free_transport_row(
    vehicle: TransportVehicle,
    driver_name: str,
    city: str,
    available_since: str,
) -> FreeTransportRowResponse:
    return FreeTransportRowResponse(
        driver=driver_name,
        vehicle=f"{vehicle.model.brand.name} {vehicle.model.name}",
        license_plate=vehicle.registration_number,
        city=city,
        available_since=available_since,
    )
