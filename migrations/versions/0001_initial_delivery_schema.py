"""initial delivery schema

Revision ID: 0001
Revises:
Create Date: 2026-12-10 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

VEHICLE_BRANDS: list[dict[str, str]] = [
    {"id": "11111111-1111-1111-1111-111111111101", "name": "КАМАЗ"},
    {"id": "11111111-1111-1111-1111-111111111102", "name": "МАЗ"},
    {"id": "11111111-1111-1111-1111-111111111103", "name": "Scania"},
]

VEHICLE_MODELS: list[dict[str, str]] = [
    {
        "id": "22222222-2222-2222-2222-222222222201",
        "name": "65115",
        "brand_id": "11111111-1111-1111-1111-111111111101",
    },
    {
        "id": "22222222-2222-2222-2222-222222222202",
        "name": "5337",
        "brand_id": "11111111-1111-1111-1111-111111111102",
    },
    {
        "id": "22222222-2222-2222-2222-222222222203",
        "name": "R450",
        "brand_id": "11111111-1111-1111-1111-111111111103",
    },
]


def upgrade() -> None:
    brands = sa.table(
        "vehicle_brands",
        sa.column("id", sa.Uuid),
        sa.column("name", sa.String),
    )
    models = sa.table(
        "vehicle_models",
        sa.column("id", sa.Uuid),
        sa.column("name", sa.String),
        sa.column("brand_id", sa.Uuid),
    )

    op.create_table(
        "vehicle_brands",
        sa.Column(
            "id",
            sa.Uuid(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vehicle_brands")),
        sa.UniqueConstraint("name", name=op.f("uq_vehicle_brands_name")),
    )
    op.create_table(
        "vehicle_models",
        sa.Column(
            "id",
            sa.Uuid(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("brand_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["brand_id"],
            ["vehicle_brands.id"],
            name=op.f("fk_vehicle_models_vehicle_brands_brand_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vehicle_models")),
        sa.UniqueConstraint(
            "brand_id", "name", name=op.f("uq_vehicle_models_brand_name")
        ),
    )
    op.create_table(
        "transport_vehicles",
        sa.Column(
            "id",
            sa.Uuid(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("registration_number", sa.String(length=32), nullable=False),
        sa.Column("capacity", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("model_id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["model_id"],
            ["vehicle_models.id"],
            name=op.f("fk_transport_vehicles_vehicle_models_model_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_transport_vehicles")),
        sa.UniqueConstraint(
            "company_id",
            "registration_number",
            name=op.f("uq_transport_vehicles_company_registration"),
        ),
    )
    op.create_index(
        op.f("ix_transport_vehicles_employee_id"),
        "transport_vehicles",
        ["employee_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_transport_vehicles_model_id"),
        "transport_vehicles",
        ["model_id"],
        unique=False,
    )
    op.create_table(
        "cargos",
        sa.Column(
            "id",
            sa.Uuid(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("order_id", sa.Uuid(), nullable=True),
        sa.Column("order_number", sa.Integer(), nullable=True),
        sa.Column("loading_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("unloading_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("production_address", sa.String(length=512), nullable=True),
        sa.Column("delivery_address", sa.String(length=512), nullable=False),
        sa.Column("payment_type", sa.String(length=64), nullable=True),
        sa.Column("order_amount", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("volume", sa.Numeric(precision=18, scale=3), nullable=False),
        sa.Column("weight", sa.Numeric(precision=18, scale=3), nullable=False),
        sa.Column("dimensions", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=48), nullable=False),
        sa.Column("logistic_company_id", sa.Uuid(), nullable=True),
        sa.Column("driver_id", sa.Uuid(), nullable=True),
        sa.Column("driver_name", sa.String(length=256), nullable=True),
        sa.Column("employee_id", sa.Uuid(), nullable=True),
        sa.Column("transport_vehicle_id", sa.Uuid(), nullable=True),
        sa.Column("vehicle_display_name", sa.String(length=256), nullable=True),
        sa.Column("license_plate", sa.String(length=32), nullable=True),
        sa.Column(
            "order_lines",
            JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cargos")),
    )
    op.create_index(
        op.f("ix_cargos_driver_id"), "cargos", ["driver_id"], unique=False
    )
    op.create_index(
        "ix_cargos_loading_date", "cargos", ["loading_date"], unique=False
    )
    op.create_index(
        op.f("ix_cargos_logistic_company_id"),
        "cargos",
        ["logistic_company_id"],
        unique=False,
    )
    op.create_index(op.f("ix_cargos_status"), "cargos", ["status"], unique=False)
    op.create_index(
        op.f("ix_cargos_transport_vehicle_id"),
        "cargos",
        ["transport_vehicle_id"],
        unique=False,
    )
    op.create_index(
        "uq_cargos_order_id",
        "cargos",
        ["order_id"],
        unique=True,
        postgresql_where=sa.text("order_id IS NOT NULL"),
    )
    op.create_table(
        "cargo_change_histories",
        sa.Column(
            "id",
            sa.Uuid(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("cargo_id", sa.Uuid(), nullable=False),
        sa.Column("change_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cargo_status", sa.String(length=48), nullable=False),
        sa.ForeignKeyConstraint(
            ["cargo_id"],
            ["cargos.id"],
            name=op.f("fk_cargo_change_histories_cargos_cargo_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cargo_change_histories")),
    )
    op.create_index(
        op.f("ix_cargo_change_histories_cargo_id"),
        "cargo_change_histories",
        ["cargo_id"],
        unique=False,
    )

    # Reference catalog only: the monolith seeds the very same UUIDs, and the
    # coordinator UI builds its brand/model dropdowns from these rows.
    op.bulk_insert(brands, VEHICLE_BRANDS)
    op.bulk_insert(models, VEHICLE_MODELS)


def downgrade() -> None:
    op.drop_index(
        op.f("ix_cargo_change_histories_cargo_id"),
        table_name="cargo_change_histories",
    )
    op.drop_table("cargo_change_histories")
    op.drop_index("uq_cargos_order_id", table_name="cargos")
    op.drop_index(op.f("ix_cargos_transport_vehicle_id"), table_name="cargos")
    op.drop_index(op.f("ix_cargos_status"), table_name="cargos")
    op.drop_index(op.f("ix_cargos_logistic_company_id"), table_name="cargos")
    op.drop_index("ix_cargos_loading_date", table_name="cargos")
    op.drop_index(op.f("ix_cargos_driver_id"), table_name="cargos")
    op.drop_table("cargos")
    op.drop_index(
        op.f("ix_transport_vehicles_model_id"), table_name="transport_vehicles"
    )
    op.drop_index(
        op.f("ix_transport_vehicles_employee_id"), table_name="transport_vehicles"
    )
    op.drop_table("transport_vehicles")
    op.drop_table("vehicle_models")
    op.drop_table("vehicle_brands")
