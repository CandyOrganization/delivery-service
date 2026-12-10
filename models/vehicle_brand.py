from uuid import UUID

from sqlalchemy import String, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from db.db import Base


class VehicleBrand(Base):
    """Reference catalog of vehicle brands."""

    __tablename__ = "vehicle_brands"
    __table_args__ = (UniqueConstraint("name", name="uq_vehicle_brands_name"),)

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
