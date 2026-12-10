from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from db.db import Base
from models.enums import CargoStatus


class CargoChangeHistory(Base):
    """Immutable audit trail of cargo status transitions."""

    __tablename__ = "cargo_change_histories"
    __table_args__ = (Index("ix_cargo_change_histories_cargo_id", "cargo_id"),)

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    cargo_id: Mapped[UUID] = mapped_column(
        ForeignKey("cargos.id", ondelete="CASCADE"), nullable=False
    )
    change_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    cargo_status: Mapped[CargoStatus] = mapped_column(String(48), nullable=False)
