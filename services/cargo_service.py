import asyncio
import logging
from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID, uuid4

from clients.order_service_client import OrderServiceClient
from clients.user_service_client import UserServiceClient
from constants import (
    CARGO_ALREADY_HANDLED_ERROR,
    CARGO_CREATE_FAILED_ERROR,
    CARGO_NOT_FOUND_ERROR,
    COORDINATOR_ONLY_ERROR,
    DRIVER_BUSY_ERROR,
    DRIVER_NOT_FOUND_ERROR,
    DRIVER_NOT_SELECTED_ERROR,
    DRIVER_ONLY_ERROR,
    INSUFFICIENT_RIGHTS_ERROR,
    MAX_PAGE_SIZE,
    MIN_PAGE,
    MIN_PAGE_SIZE,
    NO_ORDER_ERROR,
    ORDER_SYNC_WARNING,
    VEHICLE_BUSY_ERROR,
    VEHICLE_NOT_DRIVER_ERROR,
    VEHICLE_NOT_FOUND_ERROR,
    VEHICLE_NOT_SELECTED_ERROR,
)
from exceptions import (
    BusinessRuleError,
    ForbiddenError,
    NotFoundError,
    UpstreamServiceError,
)
from identity import Identity
from mappers.cargo import (
    apply_driver_assignment,
    cargo_from_create,
    to_cargo_list,
    to_cargo_response,
    to_history,
)
from models.cargo import Cargo
from models.enums import CargoStatus, UserRole
from models.transport_vehicle import TransportVehicle
from repositories.cargo_repository import CargoRepository
from repositories.transport_vehicle_repository import TransportVehicleRepository
from schemas.cargo import (
    AssignDriverRequest,
    AssignDriverResponse,
    CargoListResponse,
    CargoResponse,
)
from schemas.internal import CargoCreate, CargoCreated, DriverAvailabilityResponse
from schemas.upstream import DriverProfileSnapshot

logger = logging.getLogger(__name__)

EMPTY_UUID = UUID(int=0)
UNASSIGNED = CargoStatus.NOT_ASSIGNED_TO_LOGISTIC_COMPANY


class CargoService:
    """Cargo queries, creation from an order snapshot and driver assignment.

    The monolith's `EnsurePendingCargosFromOrdersAsync` is deliberately absent:
    cargos are created only by order-service via `POST /internal/cargos`.
    """

    def __init__(
        self,
        cargos: CargoRepository,
        vehicles: TransportVehicleRepository,
        users: UserServiceClient,
        orders: OrderServiceClient,
    ) -> None:
        self._cargos = cargos
        self._vehicles = vehicles
        self._users = users
        self._orders = orders

    async def list_pending_for_coordinator(
        self, identity: Identity, page: int, page_size: int
    ) -> CargoListResponse:
        _require_coordinator(identity)
        safe_page, safe_size = _paging(page, page_size)
        cargos, total = await self._cargos.list_pending(safe_page, safe_size)
        return to_cargo_list(cargos, total, safe_page, safe_size)

    async def list_active_for_coordinator(
        self, identity: Identity, page: int, page_size: int
    ) -> CargoListResponse:
        _require_coordinator(identity)
        company_id = identity.require_company_id()
        safe_page, safe_size = _paging(page, page_size)
        cargos, total = await self._cargos.list_active_by_company(
            company_id, safe_page, safe_size
        )
        return to_cargo_list(cargos, total, safe_page, safe_size)

    async def list_for_coordinator(
        self,
        identity: Identity,
        status: CargoStatus | None,
        page: int,
        page_size: int,
    ) -> CargoListResponse:
        _require_coordinator(identity)
        company_id = identity.require_company_id()
        safe_page, safe_size = _paging(page, page_size)
        cargos, total = await self._cargos.list_for_coordinator(
            company_id, status, safe_page, safe_size
        )
        return to_cargo_list(cargos, total, safe_page, safe_size)

    async def list_active_for_driver(
        self, identity: Identity, page: int, page_size: int
    ) -> CargoListResponse:
        if identity.role is not UserRole.DRIVER:
            raise ForbiddenError(DRIVER_ONLY_ERROR)
        safe_page, safe_size = _paging(page, page_size)
        cargos, total = await self._cargos.list_active_by_driver(
            identity.user_id, safe_page, safe_size
        )
        return to_cargo_list(cargos, total, safe_page, safe_size)

    async def get_by_id(self, identity: Identity, cargo_id: UUID) -> CargoResponse:
        cargo = await self._cargos.get_by_id(cargo_id)
        if cargo is None:
            raise NotFoundError(CARGO_NOT_FOUND_ERROR)
        _ensure_can_read(identity, cargo)
        return to_cargo_response(cargo)

    async def create_from_order(self, request: CargoCreate) -> CargoCreated:
        """Create a cargo for an order; repeated calls return the same cargo."""
        existing = await self._cargos.get_by_order_id(request.order_id)
        if existing is not None:
            return CargoCreated(cargo_id=existing.id)

        now = datetime.now(UTC)
        cargo = cargo_from_create(request, uuid4(), now)
        created = await self._cargos.save_new(
            cargo, to_history(cargo.id, cargo.status, now)
        )
        if not created:
            return await self._cargo_of_concurrent_request(request.order_id)
        return CargoCreated(cargo_id=cargo.id)

    async def _cargo_of_concurrent_request(self, order_id: UUID) -> CargoCreated:
        concurrent = await self._cargos.get_by_order_id(order_id)
        if concurrent is None:
            raise BusinessRuleError(CARGO_CREATE_FAILED_ERROR)
        return CargoCreated(cargo_id=concurrent.id)

    async def assign_driver(
        self,
        identity: Identity,
        cargo_id: UUID,
        request: AssignDriverRequest,
    ) -> AssignDriverResponse:
        _require_coordinator(identity)
        company_id = identity.require_company_id()
        driver_id = _require_id(request.driver_id, DRIVER_NOT_SELECTED_ERROR)
        vehicle_id = _require_id(
            request.transport_vehicle_id, VEHICLE_NOT_SELECTED_ERROR
        )

        cargo = await self._cargos.get_by_id(cargo_id)
        if cargo is None:
            raise BusinessRuleError(CARGO_ALREADY_HANDLED_ERROR)
        # `status` is read back from a varchar column, so compare by value.
        if cargo.status != UNASSIGNED:
            raise BusinessRuleError(CARGO_ALREADY_HANDLED_ERROR)

        driver = await self._resolve_driver(driver_id, company_id)
        vehicle = await self._resolve_vehicle(vehicle_id, company_id, driver)

        now = datetime.now(UTC)
        apply_driver_assignment(cargo, driver, vehicle, company_id, now)
        self._cargos.add(to_history(cargo.id, cargo.status, now))
        await self._cargos.commit()
        return await self._ship_order(cargo)

    async def _resolve_driver(
        self, driver_id: UUID, company_id: UUID
    ) -> DriverProfileSnapshot:
        user, profile = await asyncio.gather(
            self._users.get_user(driver_id),
            self._users.get_driver_profile(driver_id),
        )
        if user is None or user.role is not UserRole.DRIVER or profile is None:
            raise BusinessRuleError(DRIVER_NOT_FOUND_ERROR)
        if profile.company_id != company_id:
            raise BusinessRuleError(DRIVER_NOT_FOUND_ERROR)
        if await self._cargos.has_active_cargo_for_driver(driver_id):
            raise BusinessRuleError(DRIVER_BUSY_ERROR)
        return profile

    async def _resolve_vehicle(
        self,
        vehicle_id: UUID,
        company_id: UUID,
        driver: DriverProfileSnapshot,
    ) -> TransportVehicle:
        vehicle = await self._vehicles.get_for_company(vehicle_id, company_id)
        if vehicle is None:
            raise BusinessRuleError(VEHICLE_NOT_FOUND_ERROR)
        if vehicle.employee_id != driver.employee_id:
            raise BusinessRuleError(VEHICLE_NOT_DRIVER_ERROR)
        if await self._vehicles.is_busy_on_active_cargo(vehicle.id):
            raise BusinessRuleError(VEHICLE_BUSY_ERROR)
        return vehicle

    async def _ship_order(self, cargo: Cargo) -> AssignDriverResponse:
        """Ask order-service to ship the order; never roll back the assignment."""
        if cargo.order_id is None:
            return AssignDriverResponse(order_synced=False, warning=NO_ORDER_ERROR)
        try:
            await self._orders.mark_shipped(cargo.order_id)
        except UpstreamServiceError as exc:
            logger.warning(
                "Could not mark order %s as shipped: %s", cargo.order_id, exc.message
            )
            return AssignDriverResponse(order_synced=False, warning=ORDER_SYNC_WARNING)
        return AssignDriverResponse(order_synced=True)

    async def list_driver_availability(
        self, company_ids: Sequence[UUID], driver_ids: Sequence[UUID]
    ) -> list[DriverAvailabilityResponse]:
        """Driver availability for user-service `GET /users/drivers`.

        A driver is busy when it has a cargo in an active status. Drivers this
        service has never seen are absent from the answer, and callers treat a
        missing entry as available; pass `driverIds` for an explicit check.
        """
        ids = list(driver_ids)
        if not ids:
            ids = await self._cargos.list_known_driver_ids(company_ids)
        busy = await self._cargos.list_busy_driver_ids(ids)
        return [
            DriverAvailabilityResponse(
                driver_id=driver_id, is_available=driver_id not in busy
            )
            for driver_id in ids
        ]


def _require_coordinator(identity: Identity) -> None:
    if identity.role is not UserRole.COORDINATOR:
        raise ForbiddenError(COORDINATOR_ONLY_ERROR)


def _ensure_can_read(identity: Identity, cargo: Cargo) -> None:
    match identity.role:
        case UserRole.COORDINATOR:
            if cargo.logistic_company_id != identity.company_id:
                raise ForbiddenError(COORDINATOR_ONLY_ERROR)
        case UserRole.DRIVER:
            if cargo.driver_id != identity.user_id:
                raise ForbiddenError(DRIVER_ONLY_ERROR)
        case _:
            raise ForbiddenError(INSUFFICIENT_RIGHTS_ERROR)


def _paging(page: int, page_size: int) -> tuple[int, int]:
    safe_page = max(MIN_PAGE, page)
    safe_size = min(max(page_size, MIN_PAGE_SIZE), MAX_PAGE_SIZE)
    return safe_page, safe_size


def _require_id(value: UUID | None, error: str) -> UUID:
    if value is None or value == EMPTY_UUID:
        raise BusinessRuleError(error)
    return value
