"""savings wallets on accounts, and savings entries linked to the transfer that moved the money

Revision ID: 0003_savings_wallets
Revises: 0002_accounts
Create Date: 2026-12-16 20:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_savings_wallets"
down_revision: Union[str, Sequence[str], None] = "0002_accounts"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "accounts",
        sa.Column("is_savings", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column("savings_contributions", sa.Column("transfer_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        "fk_savings_contributions_transfer_id", "savings_contributions", "account_transfers",
        ["transfer_id"], ["id"], ondelete="CASCADE",
    )
    op.create_index(
        "ix_savings_contributions_transfer_id", "savings_contributions", ["transfer_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_savings_contributions_transfer_id", table_name="savings_contributions")
    op.drop_constraint(
        "fk_savings_contributions_transfer_id", "savings_contributions", type_="foreignkey"
    )
    op.drop_column("savings_contributions", "transfer_id")
    op.drop_column("accounts", "is_savings")
