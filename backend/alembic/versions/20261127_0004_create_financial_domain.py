"""Create agencies, agreements, transfers, and amendments.

Revision ID: 20261127_0004
Revises: 20261127_0003
Create Date: 2026-11-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261127_0004"
down_revision: str | Sequence[str] | None = "20261127_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "agencies",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("acronym", sa.String(length=30), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("synthetic", sa.Boolean(), server_default=sa.true(), nullable=False),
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
            "length(trim(code)) > 0", name=op.f("ck_agencies_code_not_blank")
        ),
        sa.CheckConstraint(
            "length(trim(name)) > 0", name=op.f("ck_agencies_name_not_blank")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_agencies")),
        sa.UniqueConstraint("code", name=op.f("uq_agencies_code")),
        sa.UniqueConstraint("name", name=op.f("uq_agencies_name")),
    )
    op.create_index("ix_agencies_name", "agencies", ["name"], unique=False)

    op.create_table(
        "agreements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("municipality_id", sa.Uuid(), nullable=False),
        sa.Column("agency_id", sa.Uuid(), nullable=False),
        sa.Column("import_id", sa.Uuid(), nullable=True),
        sa.Column("external_id", sa.String(length=100), nullable=True),
        sa.Column("agreement_number", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("planned_amount", sa.Numeric(precision=16, scale=2), nullable=True),
        sa.Column("agreed_amount", sa.Numeric(precision=16, scale=2), nullable=False),
        sa.Column(
            "committed_amount",
            sa.Numeric(precision=16, scale=2),
            server_default="0.00",
            nullable=False,
        ),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("synthetic", sa.Boolean(), server_default=sa.true(), nullable=False),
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
            "agreed_amount >= 0",
            name=op.f("ck_agreements_agreed_amount_non_negative"),
        ),
        sa.CheckConstraint(
            "committed_amount >= 0",
            name=op.f("ck_agreements_committed_amount_non_negative"),
        ),
        sa.CheckConstraint(
            "end_date >= start_date", name=op.f("ck_agreements_date_range_valid")
        ),
        sa.CheckConstraint(
            "planned_amount IS NULL OR planned_amount >= 0",
            name=op.f("ck_agreements_planned_amount_non_negative"),
        ),
        sa.CheckConstraint(
            "status IN ('PLANNED', 'ACTIVE', 'COMPLETED', 'CANCELLED', 'SUSPENDED')",
            name=op.f("ck_agreements_status_allowed"),
        ),
        sa.ForeignKeyConstraint(
            ["agency_id"],
            ["agencies.id"],
            name=op.f("fk_agreements_agency_id_agencies"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["import_id"],
            ["file_imports.id"],
            name=op.f("fk_agreements_import_id_file_imports"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["municipality_id"],
            ["municipalities.id"],
            name=op.f("fk_agreements_municipality_id_municipalities"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_agreements")),
        sa.UniqueConstraint(
            "agency_id",
            "municipality_id",
            "agreement_number",
            name=op.f("uq_agreements_business_key"),
        ),
    )
    op.create_index(
        "ix_agreements_agency_status",
        "agreements",
        ["agency_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_agreements_municipality_status",
        "agreements",
        ["municipality_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_agreements_start_end",
        "agreements",
        ["start_date", "end_date"],
        unique=False,
    )

    op.create_table(
        "amendments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("agreement_id", sa.Uuid(), nullable=False),
        sa.Column("amendment_number", sa.String(length=100), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("amount_delta", sa.Numeric(precision=16, scale=2), nullable=True),
        sa.Column("new_end_date", sa.Date(), nullable=True),
        sa.Column("signed_at", sa.Date(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("synthetic", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "kind IN ('VALUE', 'TERM', 'BOTH')",
            name=op.f("ck_amendments_kind_allowed"),
        ),
        sa.CheckConstraint(
            "kind = 'VALUE' OR new_end_date IS NOT NULL",
            name=op.f("ck_amendments_term_kind_has_date"),
        ),
        sa.CheckConstraint(
            "kind = 'TERM' OR amount_delta IS NOT NULL",
            name=op.f("ck_amendments_value_kind_has_amount"),
        ),
        sa.ForeignKeyConstraint(
            ["agreement_id"],
            ["agreements.id"],
            name=op.f("fk_amendments_agreement_id_agreements"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_amendments")),
        sa.UniqueConstraint(
            "agreement_id",
            "amendment_number",
            name=op.f("uq_amendments_business_key"),
        ),
    )
    op.create_index(
        "ix_amendments_agreement_signed_at",
        "amendments",
        ["agreement_id", "signed_at"],
        unique=False,
    )

    op.create_table(
        "transfers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("agreement_id", sa.Uuid(), nullable=False),
        sa.Column("transfer_number", sa.String(length=100), nullable=False),
        sa.Column("amount", sa.Numeric(precision=16, scale=2), nullable=False),
        sa.Column("transfer_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("synthetic", sa.Boolean(), server_default=sa.true(), nullable=False),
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
        sa.CheckConstraint("amount > 0", name=op.f("ck_transfers_amount_positive")),
        sa.CheckConstraint(
            "status IN ('SCHEDULED', 'PAID', 'CANCELLED')",
            name=op.f("ck_transfers_status_allowed"),
        ),
        sa.ForeignKeyConstraint(
            ["agreement_id"],
            ["agreements.id"],
            name=op.f("fk_transfers_agreement_id_agreements"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_transfers")),
        sa.UniqueConstraint(
            "agreement_id",
            "transfer_number",
            name=op.f("uq_transfers_business_key"),
        ),
    )
    op.create_index(
        "ix_transfers_agreement_date",
        "transfers",
        ["agreement_id", "transfer_date"],
        unique=False,
    )
    op.create_index(
        "ix_transfers_date_status",
        "transfers",
        ["transfer_date", "status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_transfers_date_status", table_name="transfers")
    op.drop_index("ix_transfers_agreement_date", table_name="transfers")
    op.drop_table("transfers")
    op.drop_index("ix_amendments_agreement_signed_at", table_name="amendments")
    op.drop_table("amendments")
    op.drop_index("ix_agreements_start_end", table_name="agreements")
    op.drop_index("ix_agreements_municipality_status", table_name="agreements")
    op.drop_index("ix_agreements_agency_status", table_name="agreements")
    op.drop_table("agreements")
    op.drop_index("ix_agencies_name", table_name="agencies")
    op.drop_table("agencies")
