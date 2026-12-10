from typing import Annotated

from fastapi import APIRouter, Depends

from dependencies import get_identity, get_transport_vehicle_service
from identity import Identity
from schemas.report import FreeTransportRowResponse
from services.transport_vehicle_service import TransportVehicleService

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/coordinator/free-transport")
async def get_free_transport(
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[TransportVehicleService, Depends(get_transport_vehicle_service)],
) -> list[FreeTransportRowResponse]:
    return await service.free_transport_report(identity)
