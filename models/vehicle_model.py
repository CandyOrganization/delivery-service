from uuid import UUID

from sqlalchemy import ForeignKey, String, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.db import Base
from models.vehicle_brand import VehicleBrand


class VehicleModel(Base):
    """Reference catalog of vehicle models, grouped by brand."""

    __tablename__ = "vehicle_models"
    __table_args__ = (
        UniqueConstraint("brand_id", "name", name="uq_vehicle_models_brand_name"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    brand_id: Mapped[UUID] = mapped_column(
        ForeignKey("vehicle_brands.id", ondelete="RESTRICT"), nullable=False
    )

    brand: Mapped[VehicleBrand] = relationship(lazy="joined", viewonly=True)
