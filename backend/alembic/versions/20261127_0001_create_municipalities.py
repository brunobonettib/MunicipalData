"""Create municipalities table.

Revision ID: 20261127_0001
Revises:
Create Date: 2026-11-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261127_0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "municipalities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("ibge_code", sa.String(length=7), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("region", sa.String(length=100), nullable=False),
        sa.Column("state", sa.String(length=2), nullable=False),
        sa.Column("population", sa.Integer(), nullable=True),
        sa.Column("data_source", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "data_source IN ('manual', 'ibge')",
            name=op.f("ck_municipalities_data_source_allowed"),
        ),
        sa.CheckConstraint(
            "ibge_code ~ '^42[0-9]{5}$'",
            name=op.f("ck_municipalities_ibge_code_sc_format"),
        ),
        sa.CheckConstraint(
            "population IS NULL OR population >= 0",
            name=op.f("ck_municipalities_population_non_negative"),
        ),
        sa.CheckConstraint(
            "state = 'SC'",
            name=op.f("ck_municipalities_state_sc"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_municipalities")),
        sa.UniqueConstraint("ibge_code", name=op.f("uq_municipalities_ibge_code")),
    )
    op.create_index(
        "ix_municipalities_name",
        "municipalities",
        ["name"],
        unique=False,
    )
    op.create_index(
        "ix_municipalities_region",
        "municipalities",
        ["region"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_municipalities_region", table_name="municipalities")
    op.drop_index("ix_municipalities_name", table_name="municipalities")
    op.drop_table("municipalities")
