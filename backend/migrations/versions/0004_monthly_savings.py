"""monthly savings goals: an amount that must be put aside every month

Revision ID: 0004_monthly_savings
Revises: 0003_savings_wallets
Create Date: 2026-12-17 09:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_monthly_savings"
down_revision: Union[str, Sequence[str], None] = "0003_savings_wallets"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "savings_goals",
        sa.Column("kind", sa.String(length=16), server_default="goal", nullable=False),
    )
    op.create_check_constraint("ck_savings_goals_kind", "savings_goals", "kind IN ('goal', 'monthly')")


def downgrade() -> None:
    op.drop_constraint("ck_savings_goals_kind", "savings_goals", type_="check")
    op.drop_column("savings_goals", "kind")
