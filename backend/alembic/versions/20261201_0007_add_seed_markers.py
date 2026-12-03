"""Add durable marker for opt-in demonstration initialization.

Revision ID: 20261201_0007
Revises: 20261201_0006
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261201_0007"
down_revision: str | Sequence[str] | None = "20261201_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "seed_markers",
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column(
            "completed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("name", name=op.f("pk_seed_markers")),
    )


def downgrade() -> None:
    op.drop_table("seed_markers")
