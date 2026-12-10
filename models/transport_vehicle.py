from decimal import Decimal
from uuid import UUID

from sqlalchemy import ForeignKey, Index, Numeric, String, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.db import Base
from models.vehicle_model import VehicleModel


class TransportVehicle(Base):
    """Vehicle owned by a logistics company and assigned to a driver employee.

    `company_id` and `employee_id` are identifiers of user-service records;
    they are kept without foreign keys on purpose (MIGRATION_PLAN 3.2).
    """

    __tablename__ = "transport_vehicles"
    __table_args__ = (
        UniqueConstraint(
            "company_id",
            "registration_number",
            name="uq_transport_vehicles_company_registration",
        ),
        Index("ix_transport_vehicles_employee_id", "employee_id"),
        Index("ix_transport_vehicles_model_id", "model_id"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    registration_number: Mapped[str] = mapped_column(String(32), nullable=False)
    capacity: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    employee_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    model_id: Mapped[UUID] = mapped_column(
        ForeignKey("vehicle_models.id", ondelete="RESTRICT"), nullable=False
    )
    company_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)

    model: Mapped[VehicleModel] = relationship(lazy="joined", viewonly=True)
