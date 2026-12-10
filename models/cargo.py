from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    DateTime,
    Index,
    Numeric,
    String,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from db.db import Base
from models.enums import CargoStatus


class Cargo(Base):
    """Cargo holding snapshot copies of order, driver and vehicle data.

    Cross-service joins are forbidden (MIGRATION_PLAN 3.3): everything the UI
    shows about the order, the driver or the vehicle is stored in this row.
    """

    __tablename__ = "cargos"
    __table_args__ = (
        Index("ix_cargos_status", "status"),
        Index("ix_cargos_logistic_company_id", "logistic_company_id"),
        Index("ix_cargos_driver_id", "driver_id"),
        Index("ix_cargos_transport_vehicle_id", "transport_vehicle_id"),
        Index(
            "ix_cargos_loading_date",
            "loading_date",
        ),
        Index(
            "uq_cargos_order_id",
            "order_id",
            unique=True,
            postgresql_where=text("order_id IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    order_id: Mapped[UUID | None] = mapped_column(Uuid)
    order_number: Mapped[int | None] = mapped_column()
    loading_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    unloading_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    production_address: Mapped[str | None] = mapped_column(String(512))
    delivery_address: Mapped[str] = mapped_column(String(512), nullable=False)
    payment_type: Mapped[str | None] = mapped_column(String(64))
    order_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    volume: Mapped[Decimal] = mapped_column(Numeric(18, 3), nullable=False)
    weight: Mapped[Decimal] = mapped_column(Numeric(18, 3), nullable=False)
    dimensions: Mapped[str | None] = mapped_column(String(128))
    status: Mapped[CargoStatus] = mapped_column(String(48), nullable=False)
    logistic_company_id: Mapped[UUID | None] = mapped_column(Uuid)
    driver_id: Mapped[UUID | None] = mapped_column(Uuid)
    driver_name: Mapped[str | None] = mapped_column(String(256))
    employee_id: Mapped[UUID | None] = mapped_column(Uuid)
    transport_vehicle_id: Mapped[UUID | None] = mapped_column(Uuid)
    vehicle_display_name: Mapped[str | None] = mapped_column(String(256))
    license_plate: Mapped[str | None] = mapped_column(String(32))
    order_lines: Mapped[list[dict[str, object]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )
