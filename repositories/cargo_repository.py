from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.exc import IntegrityError

from models.cargo import Cargo
from models.cargo_change_history import CargoChangeHistory
from models.enums import ACTIVE_CARGO_STATUSES, CargoStatus
from repositories.base import BaseRepository, UnitOfWork


class CargoRepository(UnitOfWork, Protocol):
    """Access to cargos and their status history."""

    async def get_by_id(self, cargo_id: UUID) -> Cargo | None: ...

    async def get_by_order_id(self, order_id: UUID) -> Cargo | None: ...

    async def save_new(
        self, cargo: Cargo, history: CargoChangeHistory
    ) -> bool: ...

    async def list_pending(
        self, page: int, page_size: int
    ) -> tuple[list[Cargo], int]: ...

    async def list_active_by_company(
        self, company_id: UUID, page: int, page_size: int
    ) -> tuple[list[Cargo], int]: ...

    async def list_active_by_driver(
        self, driver_id: UUID, page: int, page_size: int
    ) -> tuple[list[Cargo], int]: ...

    async def list_for_coordinator(
        self,
        company_id: UUID,
        status: CargoStatus | None,
        page: int,
        page_size: int,
    ) -> tuple[list[Cargo], int]: ...

    async def has_active_cargo_for_driver(self, driver_id: UUID) -> bool: ...

    async def list_busy_driver_ids(
        self, driver_ids: Sequence[UUID]
    ) -> set[UUID]: ...

    async def list_known_driver_ids(
        self, company_ids: Sequence[UUID]
    ) -> list[UUID]: ...


class SqlCargoRepository(BaseRepository):
    async def get_by_id(self, cargo_id: UUID) -> Cargo | None:
        return await self.db.get(Cargo, cargo_id)

    async def get_by_order_id(self, order_id: UUID) -> Cargo | None:
        statement = select(Cargo).where(Cargo.order_id == order_id)
        return await self.db.scalar(statement)

    async def save_new(self, cargo: Cargo, history: CargoChangeHistory) -> bool:
        """Insert a cargo with its first history row.

        Returns False when a concurrent request already created the cargo for
        the same order: the unique index on `order_id` makes creation idempotent.
        """
        self.db.add(cargo)
        self.db.add(history)
        try:
            await self.db.commit()
        except IntegrityError:
            await self.db.rollback()
            return False
        return True

    async def list_pending(
        self, page: int, page_size: int
    ) -> tuple[list[Cargo], int]:
        conditions = [Cargo.status == CargoStatus.NOT_ASSIGNED_TO_LOGISTIC_COMPANY]
        return await self._paginate(conditions, page, page_size)

    async def list_active_by_company(
        self, company_id: UUID, page: int, page_size: int
    ) -> tuple[list[Cargo], int]:
        conditions = [
            Cargo.logistic_company_id == company_id,
            Cargo.status.in_(list(ACTIVE_CARGO_STATUSES)),
        ]
        return await self._paginate(conditions, page, page_size)

    async def list_active_by_driver(
        self, driver_id: UUID, page: int, page_size: int
    ) -> tuple[list[Cargo], int]:
        conditions = [
            Cargo.driver_id == driver_id,
            Cargo.status.in_(list(ACTIVE_CARGO_STATUSES)),
        ]
        return await self._paginate(conditions, page, page_size)

    async def list_for_coordinator(
        self,
        company_id: UUID,
        status: CargoStatus | None,
        page: int,
        page_size: int,
    ) -> tuple[list[Cargo], int]:
        conditions: list[ColumnElement[bool]] = [
            or_(
                Cargo.status == CargoStatus.NOT_ASSIGNED_TO_LOGISTIC_COMPANY,
                Cargo.logistic_company_id == company_id,
            )
        ]
        if status is not None:
            conditions.append(Cargo.status == status)
        return await self._paginate(conditions, page, page_size)

    async def has_active_cargo_for_driver(self, driver_id: UUID) -> bool:
        statement = (
            select(Cargo.id)
            .where(
                Cargo.driver_id == driver_id,
                Cargo.status.in_(list(ACTIVE_CARGO_STATUSES)),
            )
            .limit(1)
        )
        return await self.db.scalar(statement) is not None

    async def list_busy_driver_ids(self, driver_ids: Sequence[UUID]) -> set[UUID]:
        if not driver_ids:
            return set()
        statement = select(Cargo.driver_id).where(
            Cargo.driver_id.in_(driver_ids),
            Cargo.status.in_(list(ACTIVE_CARGO_STATUSES)),
        )
        scalars = await self.db.scalars(statement)
        return {driver_id for driver_id in scalars if driver_id}

    async def list_known_driver_ids(self, company_ids: Sequence[UUID]) -> list[UUID]:
        """Drivers this service has seen for the given logistic companies."""
        if not company_ids:
            return []
        statement = (
            select(Cargo.driver_id)
            .where(
                Cargo.logistic_company_id.in_(company_ids),
                Cargo.driver_id.is_not(None),
            )
            .distinct()
        )
        scalars = await self.db.scalars(statement)
        return [driver_id for driver_id in scalars if driver_id]

    async def _paginate(
        self, conditions: Sequence[ColumnElement[bool]], page: int, page_size: int
    ) -> tuple[list[Cargo], int]:
        where = and_(*conditions)
        total = await self.db.scalar(
            select(func.count()).select_from(Cargo).where(where)
        )
        items = await self.db.scalars(
            select(Cargo)
            .where(where)
            .order_by(Cargo.loading_date.desc(), Cargo.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(items), int(total or 0)
