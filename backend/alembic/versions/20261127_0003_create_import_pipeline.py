"""Create file import history, staging rows, and issues.

Revision ID: 20261127_0003
Revises: 20261127_0002
Create Date: 2026-11-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261127_0003"
down_revision: str | Sequence[str] | None = "20261127_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "file_imports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("file_hash", sa.String(length=64), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("total_records", sa.Integer(), nullable=False),
        sa.Column("valid_records", sa.Integer(), nullable=False),
        sa.Column("invalid_records", sa.Integer(), nullable=False),
        sa.Column("duplicate_records", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "processed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "duplicate_records >= 0",
            name=op.f("ck_file_imports_duplicate_records_non_negative"),
        ),
        sa.CheckConstraint(
            "file_size > 0",
            name=op.f("ck_file_imports_file_size_positive"),
        ),
        sa.CheckConstraint(
            "invalid_records >= 0",
            name=op.f("ck_file_imports_invalid_records_non_negative"),
        ),
        sa.CheckConstraint(
            "status IN ('completed', 'completed_with_errors', 'failed')",
            name=op.f("ck_file_imports_status_allowed"),
        ),
        sa.CheckConstraint(
            "total_records >= 0",
            name=op.f("ck_file_imports_total_records_non_negative"),
        ),
        sa.CheckConstraint(
            "valid_records >= 0",
            name=op.f("ck_file_imports_valid_records_non_negative"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_file_imports")),
        sa.UniqueConstraint("file_hash", name=op.f("uq_file_imports_file_hash")),
    )
    op.create_index(
        "ix_file_imports_status_created_at",
        "file_imports",
        ["status", "created_at"],
        unique=False,
    )
    op.create_table(
        "import_errors",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("import_id", sa.Uuid(), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=True),
        sa.Column("field", sa.String(length=100), nullable=True),
        sa.Column("code", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["import_id"],
            ["file_imports.id"],
            name=op.f("fk_import_errors_import_id_file_imports"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_import_errors")),
    )
    op.create_index(
        "ix_import_errors_import_id_row_number",
        "import_errors",
        ["import_id", "row_number"],
        unique=False,
    )
    op.create_table(
        "import_rows",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("import_id", sa.Uuid(), nullable=False),
        sa.Column("source_row", sa.Integer(), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["import_id"],
            ["file_imports.id"],
            name=op.f("fk_import_rows_import_id_file_imports"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_import_rows")),
    )
    op.create_index(
        "ix_import_rows_import_id_source_row",
        "import_rows",
        ["import_id", "source_row"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_import_rows_import_id_source_row", table_name="import_rows")
    op.drop_table("import_rows")
    op.drop_index(
        "ix_import_errors_import_id_row_number",
        table_name="import_errors",
    )
    op.drop_table("import_errors")
    op.drop_index("ix_file_imports_status_created_at", table_name="file_imports")
    op.drop_table("file_imports")
