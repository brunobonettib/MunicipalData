"""Enforce exact amendment field semantics.

Revision ID: 20261201_0006
Revises: 20261128_0005
Create Date: 2026-12-01
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20261201_0006"
down_revision: str | Sequence[str] | None = "20261128_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_EXACT_SEMANTICS = (
    "(kind = 'VALUE' AND amount_delta IS NOT NULL AND new_end_date IS NULL) "
    "OR (kind = 'TERM' AND amount_delta IS NULL AND new_end_date IS NOT NULL) "
    "OR (kind = 'BOTH' AND amount_delta IS NOT NULL AND new_end_date IS NOT NULL)"
)


def upgrade() -> None:
    # Phase 10 audited the existing database first: zero incompatible rows.
    op.create_check_constraint(
        "ck_amendments_fields_match_kind",
        "amendments",
        _EXACT_SEMANTICS,
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_amendments_fields_match_kind",
        "amendments",
        type_="check",
    )
