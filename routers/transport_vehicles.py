from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from dependencies import get_identity, get_transport_vehicle_service
from identity import Identity
from schemas.transport_vehicle import (
    TransportVehicleCreate,
    TransportVehicleResponse,
    VehicleBrandResponse,
    VehicleModelResponse,
)
from services.transport_vehicle_service import TransportVehicleService

router = APIRouter(prefix="/transport-vehicles", tags=["transport-vehicles"])


@router.get("/brands")
async def list_brands(
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[TransportVehicleService, Depends(get_transport_vehicle_service)],
) -> list[VehicleBrandResponse]:
    return await service.list_brands(identity)


@router.get("/models")
async def list_models(
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[TransportVehicleService, Depends(get_transport_vehicle_service)],
    brand_id: Annotated[UUID | None, Query(alias="brandId")] = None,
) -> list[VehicleModelResponse]:
    return await service.list_models(identity, brand_id)


@router.get("/available")
async def list_available(
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[TransportVehicleService, Depends(get_transport_vehicle_service)],
    driver_id: Annotated[UUID | None, Query(alias="driverId")] = None,
) -> list[TransportVehicleResponse]:
    return await service.list_available(identity, driver_id)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_vehicle(
    request: TransportVehicleCreate,
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[TransportVehicleService, Depends(get_transport_vehicle_service)],
) -> TransportVehicleResponse:
    return await service.create(identity, request)
