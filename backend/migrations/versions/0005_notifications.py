"""notifications, starting with the nightly suggestion to move money to savings

Revision ID: 0005_notifications
Revises: 0004_monthly_savings
Create Date: 2026-12-17 12:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005_notifications"
down_revision: Union[str, Sequence[str], None] = "0004_monthly_savings"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "notifications",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("space_id", sa.UUID(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.CheckConstraint("kind IN ('sweep')", name="ck_notifications_kind"),
        sa.UniqueConstraint("space_id", "kind", "day", name="uq_notifications_space_kind_day"),
        sa.ForeignKeyConstraint(["space_id"], ["spaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_notifications_space_id", "notifications", ["space_id"])
    op.create_table(
        "notification_actions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("notification_id", sa.UUID(), nullable=False),
        sa.Column("from_account_id", sa.UUID(), nullable=False),
        sa.Column("to_account_id", sa.UUID(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("transfer_id", sa.UUID(), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "status IN ('pending', 'done', 'dismissed', 'expired')", name="ck_notification_actions_status"
        ),
        sa.CheckConstraint("amount > 0", name="ck_notification_actions_amount"),
        sa.ForeignKeyConstraint(["notification_id"], ["notifications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["from_account_id"], ["accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["to_account_id"], ["accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["transfer_id"], ["account_transfers.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_notification_actions_notification_id", "notification_actions", ["notification_id"])
    op.create_index("ix_notification_actions_from_account_id", "notification_actions", ["from_account_id"])
    op.create_index("ix_notification_actions_to_account_id", "notification_actions", ["to_account_id"])


def downgrade() -> None:
    op.drop_table("notification_actions")
    op.drop_table("notifications")
