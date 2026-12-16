"""accounts (banks, wallets) with opening balances, transfers, and account links on money entries

Revision ID: 0002_accounts
Revises: 0001_baseline
Create Date: 2026-12-16 12:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_accounts"
down_revision: Union[str, Sequence[str], None] = "0001_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "accounts",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("space_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("kind", sa.String(length=16), server_default="bank", nullable=False),
        sa.Column("color", sa.String(length=16), nullable=True),
        sa.Column("opening_balance", sa.Numeric(12, 2), server_default=sa.text("0"), nullable=False),
        sa.Column("opening_date", sa.Date(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("kind IN ('bank', 'wallet', 'cash')", name="ck_accounts_kind"),
        sa.ForeignKeyConstraint(["space_id"], ["spaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_accounts_space_id", "accounts", ["space_id"])

    op.create_table(
        "account_transfers",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("space_id", sa.UUID(), nullable=False),
        sa.Column("from_account_id", sa.UUID(), nullable=False),
        sa.Column("to_account_id", sa.UUID(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("happened_on", sa.Date(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_account_transfers_amount"),
        sa.CheckConstraint("from_account_id <> to_account_id", name="ck_account_transfers_distinct"),
        sa.ForeignKeyConstraint(["space_id"], ["spaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["from_account_id"], ["accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["to_account_id"], ["accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_account_transfers_space_id", "account_transfers", ["space_id"])
    op.create_index("ix_account_transfers_from_account_id", "account_transfers", ["from_account_id"])
    op.create_index("ix_account_transfers_to_account_id", "account_transfers", ["to_account_id"])
    op.create_index("ix_account_transfers_happened_on", "account_transfers", ["happened_on"])

    for table in ("expenses", "incomes"):
        op.add_column(table, sa.Column("account_id", sa.UUID(), nullable=True))
        op.create_foreign_key(
            f"fk_{table}_account_id", table, "accounts", ["account_id"], ["id"], ondelete="SET NULL"
        )
        op.create_index(f"ix_{table}_account_id", table, ["account_id"])


def downgrade() -> None:
    for table in ("incomes", "expenses"):
        op.drop_index(f"ix_{table}_account_id", table_name=table)
        op.drop_constraint(f"fk_{table}_account_id", table, type_="foreignkey")
        op.drop_column(table, "account_id")
    op.drop_table("account_transfers")
    op.drop_table("accounts")
