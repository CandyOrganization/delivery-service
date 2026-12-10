from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from dependencies import get_cargo_service, get_identity
from identity import Identity
from models.enums import CargoStatus
from schemas.cargo import (
    AssignDriverRequest,
    AssignDriverResponse,
    CargoListResponse,
    CargoResponse,
)
from services.cargo_service import CargoService

router = APIRouter(prefix="/cargo", tags=["cargo"])


@router.get("/coordinator/pending")
async def list_pending_for_coordinator(
    identity: Annotated[Identity, Depends(get_identity)],
    cargo_service: Annotated[CargoService, Depends(get_cargo_service)],
    page: Annotated[int, Query()] = 1,
    page_size: Annotated[int, Query(alias="pageSize")] = 20,
) -> CargoListResponse:
    return await cargo_service.list_pending_for_coordinator(identity, page, page_size)


@router.get("/coordinator/active")
async def list_active_for_coordinator(
    identity: Annotated[Identity, Depends(get_identity)],
    cargo_service: Annotated[CargoService, Depends(get_cargo_service)],
    page: Annotated[int, Query()] = 1,
    page_size: Annotated[int, Query(alias="pageSize")] = 20,
) -> CargoListResponse:
    return await cargo_service.list_active_for_coordinator(identity, page, page_size)


@router.get("/coordinator")
async def list_for_coordinator(
    identity: Annotated[Identity, Depends(get_identity)],
    cargo_service: Annotated[CargoService, Depends(get_cargo_service)],
    status: Annotated[CargoStatus | None, Query()] = None,
    page: Annotated[int, Query()] = 1,
    page_size: Annotated[int, Query(alias="pageSize")] = 20,
) -> CargoListResponse:
    return await cargo_service.list_for_coordinator(identity, status, page, page_size)


@router.get("/driver/active")
async def list_active_for_driver(
    identity: Annotated[Identity, Depends(get_identity)],
    cargo_service: Annotated[CargoService, Depends(get_cargo_service)],
    page: Annotated[int, Query()] = 1,
    page_size: Annotated[int, Query(alias="pageSize")] = 20,
) -> CargoListResponse:
    return await cargo_service.list_active_for_driver(identity, page, page_size)


@router.get("/{cargo_id}")
async def get_cargo(
    cargo_id: UUID,
    identity: Annotated[Identity, Depends(get_identity)],
    cargo_service: Annotated[CargoService, Depends(get_cargo_service)],
) -> CargoResponse:
    return await cargo_service.get_by_id(identity, cargo_id)


@router.post("/{cargo_id}/assign-driver")
async def assign_driver(
    cargo_id: UUID,
    request: AssignDriverRequest,
    identity: Annotated[Identity, Depends(get_identity)],
    cargo_service: Annotated[CargoService, Depends(get_cargo_service)],
) -> AssignDriverResponse:
    return await cargo_service.assign_driver(identity, cargo_id, request)
