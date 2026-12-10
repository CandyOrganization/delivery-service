"""Composition root: settings, shared clients and per-request service wiring."""

from functools import lru_cache
from typing import Annotated

import httpx
from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from clients.http_api import HttpApi
from clients.order_service_client import HttpOrderServiceClient, OrderServiceClient
from clients.user_service_client import HttpUserServiceClient, UserServiceClient
from config import get_settings
from db.db import get_async_session
from identity import (
    COMPANY_ID_HEADER,
    USER_EMAIL_HEADER,
    USER_ID_HEADER,
    USER_ROLE_HEADER,
    Identity,
    parse_identity,
)
from repositories.cargo_repository import SqlCargoRepository
from repositories.transport_vehicle_repository import SqlTransportVehicleRepository
from repositories.vehicle_catalog_repository import SqlVehicleCatalogRepository
from services.cargo_service import CargoService
from services.transport_vehicle_service import TransportVehicleService


@lru_cache(maxsize=1)
def get_http_client() -> httpx.AsyncClient:
    """One pooled client for every upstream call; closed on shutdown."""
    settings = get_settings()
    return httpx.AsyncClient(
        timeout=httpx.Timeout(settings.service_http_timeout_seconds),
        headers={"Accept": "application/json"},
    )


@lru_cache(maxsize=1)
def get_user_service_client() -> UserServiceClient:
    api = HttpApi(
        http=get_http_client(),
        base_url=get_settings().user_service_base_url,
        name="user-service",
    )
    return HttpUserServiceClient(api)


@lru_cache(maxsize=1)
def get_order_service_client() -> OrderServiceClient:
    api = HttpApi(
        http=get_http_client(),
        base_url=get_settings().order_service_base_url,
        name="order-service",
    )
    return HttpOrderServiceClient(api)


def get_identity(
    x_user_id: Annotated[str | None, Header(alias=USER_ID_HEADER)] = None,
    x_user_role: Annotated[str | None, Header(alias=USER_ROLE_HEADER)] = None,
    x_company_id: Annotated[str | None, Header(alias=COMPANY_ID_HEADER)] = None,
    x_user_email: Annotated[str | None, Header(alias=USER_EMAIL_HEADER)] = None,
) -> Identity:
    """Read the identity the gateway asserts; JWT itself is not parsed here."""
    return parse_identity(x_user_id, x_user_role, x_company_id, x_user_email)


def get_cargo_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> CargoService:
    return CargoService(
        cargos=SqlCargoRepository(session),
        vehicles=SqlTransportVehicleRepository(session),
        users=get_user_service_client(),
        orders=get_order_service_client(),
    )


def get_transport_vehicle_service(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> TransportVehicleService:
    return TransportVehicleService(
        vehicles=SqlTransportVehicleRepository(session),
        catalog=SqlVehicleCatalogRepository(session),
        users=get_user_service_client(),
    )
