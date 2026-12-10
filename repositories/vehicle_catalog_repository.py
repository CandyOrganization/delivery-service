from typing import Protocol
from uuid import UUID

from sqlalchemy import select

from models.vehicle_brand import VehicleBrand
from models.vehicle_model import VehicleModel
from repositories.base import BaseRepository


class VehicleCatalogRepository(Protocol):
    """Read access to the vehicle brand and model reference catalog."""

    async def list_brands(self) -> list[VehicleBrand]: ...

    async def list_models(self, brand_id: UUID | None) -> list[VehicleModel]: ...

    async def get_model(self, model_id: UUID) -> VehicleModel | None: ...


class SqlVehicleCatalogRepository(BaseRepository):
    async def list_brands(self) -> list[VehicleBrand]:
        statement = select(VehicleBrand).order_by(VehicleBrand.name)
        return list(await self.db.scalars(statement))

    async def list_models(self, brand_id: UUID | None) -> list[VehicleModel]:
        statement = select(VehicleModel).join(VehicleModel.brand)
        if brand_id is not None:
            statement = statement.where(VehicleModel.brand_id == brand_id)
        statement = statement.order_by(VehicleBrand.name, VehicleModel.name)
        return list(await self.db.scalars(statement))

    async def get_model(self, model_id: UUID) -> VehicleModel | None:
        return await self.db.get(VehicleModel, model_id)
