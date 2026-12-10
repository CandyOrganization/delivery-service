import logging
from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID, uuid4

from clients.user_service_client import UserServiceClient
from constants import (
    AVAILABLE_SINCE_FORMAT,
    CAPACITY_INVALID_ERROR,
    COORDINATOR_ONLY_ERROR,
    DRIVER_NOT_FOUND_ERROR,
    EMPLOYEE_NOT_FOUND_ERROR,
    NOT_A_DRIVER_ERROR,
    REGISTRATION_EXISTS_ERROR,
    REGISTRATION_MISSING_ERROR,
    VEHICLE_CREATE_FAILED_ERROR,
    VEHICLE_MODEL_NOT_FOUND_ERROR,
)
from exceptions import BusinessRuleError, ForbiddenError, UpstreamServiceError
from identity import Identity
from mappers.transport_vehicle import (
    to_available_vehicle_response,
    to_brand_response,
    to_free_transport_row,
    to_model_response,
    to_transport_vehicle,
    to_vehicle_response,
)
from models.enums import UserRole
from models.transport_vehicle import TransportVehicle
from repositories.transport_vehicle_repository import TransportVehicleRepository
from repositories.vehicle_catalog_repository import VehicleCatalogRepository
from schemas.report import FreeTransportRowResponse
from schemas.transport_vehicle import (
    AvailableVehicleResponse,
    TransportVehicleCreate,
    TransportVehicleResponse,
    VehicleBrandResponse,
    VehicleModelResponse,
)
from schemas.upstream import EmployeeSnapshot

logger = logging.getLogger(__name__)


class TransportVehicleService:
    """Vehicle catalog, registration, availability and the free-transport report.

    Driver names and the company city come from user-service, never from a join
    (MIGRATION_PLAN 4.5). When user-service is unreachable the rows are still
    returned with empty names instead of failing the request.
    """

    def __init__(
        self,
        vehicles: TransportVehicleRepository,
        catalog: VehicleCatalogRepository,
        users: UserServiceClient,
    ) -> None:
        self._vehicles = vehicles
        self._catalog = catalog
        self._users = users

    async def list_brands(self, identity: Identity) -> list[VehicleBrandResponse]:
        _require_coordinator(identity)
        brands = await self._catalog.list_brands()
        return [to_brand_response(brand) for brand in brands]

    async def list_models(
        self, identity: Identity, brand_id: UUID | None
    ) -> list[VehicleModelResponse]:
        _require_coordinator(identity)
        models = await self._catalog.list_models(brand_id)
        return [to_model_response(model) for model in models]

    async def create(
        self, identity: Identity, request: TransportVehicleCreate
    ) -> TransportVehicleResponse:
        _require_coordinator(identity)
        company_id = identity.require_company_id()
        registration = request.registration_number.strip()
        if not registration:
            raise BusinessRuleError(REGISTRATION_MISSING_ERROR)
        if request.capacity <= 0:
            raise BusinessRuleError(CAPACITY_INVALID_ERROR)
        if await self._vehicles.registration_exists(company_id, registration):
            raise BusinessRuleError(REGISTRATION_EXISTS_ERROR)
        if await self._catalog.get_model(request.model_id) is None:
            raise BusinessRuleError(VEHICLE_MODEL_NOT_FOUND_ERROR)

        employee = await self._resolve_employee(request.employee_id, company_id)
        await self._ensure_employee_is_a_driver(request.driver_id, employee.id)

        vehicle_id = uuid4()
        self._vehicles.add(
            to_transport_vehicle(request, vehicle_id, employee.id, company_id)
        )
        await self._vehicles.commit()

        created = await self._vehicles.get_for_company(vehicle_id, company_id)
        if created is None:
            raise BusinessRuleError(VEHICLE_CREATE_FAILED_ERROR)
        return to_vehicle_response(created, employee.full_name or "")

    async def list_available(
        self, identity: Identity, driver_id: UUID | None
    ) -> list[TransportVehicleResponse]:
        _require_coordinator(identity)
        company_id = identity.require_company_id()
        employee_id = await self._employee_id_of_driver(driver_id)
        vehicles = await self._vehicles.list_available(company_id, employee_id)
        names = await self._driver_names(vehicles)
        return [
            to_vehicle_response(vehicle, names.get(vehicle.employee_id, ""))
            for vehicle in vehicles
        ]

    async def list_free(
        self, company_ids: Sequence[UUID]
    ) -> list[AvailableVehicleResponse]:
        vehicles = await self._vehicles.list_free(list(company_ids) or None)
        return [to_available_vehicle_response(vehicle) for vehicle in vehicles]

    async def free_transport_report(
        self, identity: Identity
    ) -> list[FreeTransportRowResponse]:
        _require_coordinator(identity)
        company_id = identity.require_company_id()
        vehicles = await self._vehicles.list_available(company_id, None)
        names = await self._driver_names(vehicles)
        city = await self._company_city(company_id)
        available_since = datetime.now(UTC).strftime(AVAILABLE_SINCE_FORMAT)
        return [
            to_free_transport_row(
                vehicle,
                names.get(vehicle.employee_id, ""),
                city,
                available_since,
            )
            for vehicle in vehicles
        ]

    async def _resolve_employee(
        self, employee_id: UUID, company_id: UUID
    ) -> EmployeeSnapshot:
        employees = await self._users.get_employees([employee_id])
        employee = next((item for item in employees if item.id == employee_id), None)
        if employee is None or employee.company_id != company_id:
            raise BusinessRuleError(EMPLOYEE_NOT_FOUND_ERROR)
        return employee

    async def _ensure_employee_is_a_driver(
        self, driver_id: UUID | None, employee_id: UUID
    ) -> None:
        """Optional cross-check that the employee really owns a driver account.

        user-service exposes no employee-to-user lookup, so the caller has to
        send `driverId` for this check to run.
        """
        if driver_id is None:
            return
        profile = await self._users.get_driver_profile(driver_id)
        if profile is None or profile.employee_id != employee_id:
            raise BusinessRuleError(NOT_A_DRIVER_ERROR)

    async def _employee_id_of_driver(self, driver_id: UUID | None) -> UUID | None:
        if driver_id is None:
            return None
        profile = await self._users.get_driver_profile(driver_id)
        if profile is None:
            raise BusinessRuleError(DRIVER_NOT_FOUND_ERROR)
        return profile.employee_id

    async def _driver_names(
        self, vehicles: Sequence[TransportVehicle]
    ) -> dict[UUID, str]:
        employee_ids = list({vehicle.employee_id for vehicle in vehicles})
        if not employee_ids:
            return {}
        try:
            employees = await self._users.get_employees(employee_ids)
        except UpstreamServiceError as exc:
            logger.warning("Could not resolve driver names: %s", exc.message)
            return {}
        return {
            employee.id: employee.full_name
            for employee in employees
            if employee.full_name
        }

    async def _company_city(self, company_id: UUID) -> str:
        try:
            company = await self._users.get_company(company_id)
        except UpstreamServiceError as exc:
            logger.warning("Could not resolve company %s: %s", company_id, exc)
            return ""
        if company is None or not company.address:
            return ""
        return _extract_city(company.address)


def _require_coordinator(identity: Identity) -> None:
    if identity.role is not UserRole.COORDINATOR:
        raise ForbiddenError(COORDINATOR_ONLY_ERROR)


def _extract_city(address: str) -> str:
    part = address.split(",")[0].strip()
    return part or address
