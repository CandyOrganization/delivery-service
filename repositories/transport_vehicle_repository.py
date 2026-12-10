from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from sqlalchemy import ColumnElement, func, select

from models.cargo import Cargo
from models.enums import ACTIVE_CARGO_STATUSES
from models.transport_vehicle import TransportVehicle
from repositories.base import BaseRepository, UnitOfWork


class TransportVehicleRepository(UnitOfWork, Protocol):
    """Access to the vehicles of logistics companies."""

    async def get_for_company(
        self, vehicle_id: UUID, company_id: UUID
    ) -> TransportVehicle | None: ...

    async def registration_exists(self, company_id: UUID, plate: str) -> bool: ...

    async def is_busy_on_active_cargo(self, vehicle_id: UUID) -> bool: ...

    async def list_available(
        self, company_id: UUID, employee_id: UUID | None
    ) -> list[TransportVehicle]: ...

    async def list_free(
        self, company_ids: Sequence[UUID] | None
    ) -> list[TransportVehicle]: ...


class SqlTransportVehicleRepository(BaseRepository):
    async def get_for_company(
        self, vehicle_id: UUID, company_id: UUID
    ) -> TransportVehicle | None:
        statement = select(TransportVehicle).where(
            TransportVehicle.id == vehicle_id,
            TransportVehicle.company_id == company_id,
        )
        return await self.db.scalar(statement)

    async def registration_exists(self, company_id: UUID, plate: str) -> bool:
        statement = select(TransportVehicle.id).where(
            TransportVehicle.company_id == company_id,
            func.upper(TransportVehicle.registration_number) == plate.upper(),
        )
        return await self.db.scalar(statement) is not None

    async def is_busy_on_active_cargo(self, vehicle_id: UUID) -> bool:
        statement = (
            select(Cargo.id)
            .where(
                Cargo.transport_vehicle_id == vehicle_id,
                Cargo.status.in_(list(ACTIVE_CARGO_STATUSES)),
            )
            .limit(1)
        )
        return await self.db.scalar(statement) is not None

    async def list_available(
        self, company_id: UUID, employee_id: UUID | None
    ) -> list[TransportVehicle]:
        """Free vehicles of one company, optionally of a single driver."""
        conditions: list[ColumnElement[bool]] = [
            TransportVehicle.company_id == company_id,
            _not_busy_condition(),
        ]
        if employee_id is not None:
            conditions.append(TransportVehicle.employee_id == employee_id)
        return await self._list(conditions)

    async def list_free(
        self, company_ids: Sequence[UUID] | None
    ) -> list[TransportVehicle]:
        conditions: list[ColumnElement[bool]] = [_not_busy_condition()]
        if company_ids:
            conditions.append(TransportVehicle.company_id.in_(company_ids))
        return await self._list(conditions)

    async def _list(
        self, conditions: Sequence[ColumnElement[bool]]
    ) -> list[TransportVehicle]:
        statement = (
            select(TransportVehicle)
            .where(*conditions)
            .order_by(TransportVehicle.registration_number)
        )
        return list(await self.db.scalars(statement))


def _not_busy_condition() -> ColumnElement[bool]:
    busy = select(Cargo.transport_vehicle_id).where(
        Cargo.transport_vehicle_id.is_not(None),
        Cargo.status.in_(list(ACTIVE_CARGO_STATUSES)),
    )
    return TransportVehicle.id.not_in(busy)
