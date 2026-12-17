"""create parcels table

Revision ID: 0001_create_parcels
Revises:
Create Date: 2026-12-17 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0001_create_parcels"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "parcels",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("tracking_number", sa.String(length=50), nullable=False),
        sa.Column("sender_name", sa.String(length=100), nullable=False),
        sa.Column("receiver_name", sa.String(length=100), nullable=False),
        sa.Column("destination", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tracking_number", name="uq_parcels_tracking_number"),
        sa.CheckConstraint(
            "status IN ('PENDING', 'PACKED', 'SHIPPED', 'DELIVERED', 'CANCELLED')",
            name="ck_parcels_status",
        ),
    )
    op.create_index(
        "ix_parcels_status_created_id",
        "parcels",
        ["status", sa.text("created_at DESC"), sa.text("id DESC")],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_parcels_status_created_id", table_name="parcels")
    op.drop_table("parcels")
