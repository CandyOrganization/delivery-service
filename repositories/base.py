from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession


class UnitOfWork(Protocol):
    """Persistence operations shared by every repository of a request."""

    def add(self, instance: object) -> None: ...
    async def flush(self) -> None: ...
    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...


class BaseRepository:
    """Owns the session that acts as the unit of work for one request."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    def add(self, instance: object) -> None:
        self.db.add(instance)

    async def flush(self) -> None:
        await self.db.flush()

    async def commit(self) -> None:
        await self.db.commit()

    async def rollback(self) -> None:
        await self.db.rollback()
