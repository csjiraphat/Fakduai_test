"""add structured parcel address, phone, and notes

Revision ID: 0002_add_parcel_address_and_notes
Revises: 0001_create_parcels
Create Date: 2026-12-17 22:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0002_parcel_address_notes"
down_revision: Union[str, None] = "0001_create_parcels"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "parcels",
        sa.Column("receiver_phone", sa.String(length=20), nullable=False, server_default=""),
    )
    op.add_column(
        "parcels",
        sa.Column("address_line", sa.String(length=200), nullable=False, server_default=""),
    )
    op.add_column(
        "parcels",
        sa.Column("subdistrict", sa.String(length=100), nullable=False, server_default=""),
    )
    op.add_column(
        "parcels",
        sa.Column("district", sa.String(length=100), nullable=False, server_default=""),
    )
    op.add_column(
        "parcels",
        sa.Column("province", sa.String(length=100), nullable=False, server_default=""),
    )
    op.add_column(
        "parcels",
        sa.Column("postal_code", sa.String(length=10), nullable=False, server_default=""),
    )
    op.add_column(
        "parcels",
        sa.Column("notes", sa.String(length=500), nullable=True),
    )
    op.alter_column(
        "parcels",
        "destination",
        existing_type=sa.String(length=255),
        type_=sa.String(length=500),
        existing_nullable=False,
    )
    for col in (
        "receiver_phone",
        "address_line",
        "subdistrict",
        "district",
        "province",
        "postal_code",
    ):
        op.alter_column("parcels", col, server_default=None)


def downgrade() -> None:
    op.alter_column(
        "parcels",
        "destination",
        existing_type=sa.String(length=500),
        type_=sa.String(length=255),
        existing_nullable=False,
    )
    op.drop_column("parcels", "notes")
    op.drop_column("parcels", "postal_code")
    op.drop_column("parcels", "province")
    op.drop_column("parcels", "district")
    op.drop_column("parcels", "subdistrict")
    op.drop_column("parcels", "address_line")
    op.drop_column("parcels", "receiver_phone")
