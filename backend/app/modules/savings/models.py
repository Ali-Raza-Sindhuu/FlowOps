import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import TimestampMixin
from app.core.base import Base

SAVINGS_STATUSES = ("active", "achieved", "paused")
# "goal": save up to a total once. "monthly": put the amount aside every month, as a must.
SAVINGS_KINDS = ("goal", "monthly")


class SavingsGoal(TimestampMixin, Base):
    """A named thing you are saving towards, such as a birthday gift."""

    __tablename__ = "savings_goals"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'achieved', 'paused')", name="ck_savings_goals_status"
        ),
        CheckConstraint("target_amount > 0", name="ck_savings_goals_target_amount"),
        CheckConstraint("kind IN ('goal', 'monthly')", name="ck_savings_goals_kind"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    space_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("spaces.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    kind: Mapped[str] = mapped_column(
        String(16), default="goal", server_default="goal", nullable=False
    )
    note: Mapped[str | None] = mapped_column(Text)
    # For a monthly goal this is the amount needed each month.
    target_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(
        String(3), default="PKR", server_default="PKR", nullable=False
    )
    target_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(
        String(16), default="active", server_default="active", nullable=False
    )
    icon: Mapped[str | None] = mapped_column(String(64))
    color: Mapped[str | None] = mapped_column(String(16))
    sort_order: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0"), nullable=False
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SavingsContribution(TimestampMixin, Base):
    """Money put aside for, or taken back out of, one savings goal."""

    __tablename__ = "savings_contributions"
    __table_args__ = (CheckConstraint("amount <> 0", name="ck_savings_contributions_amount"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    goal_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("savings_goals.id", ondelete="CASCADE"), index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    happened_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    note: Mapped[str | None] = mapped_column(Text)
    # Set when the money was moved into a savings wallet: deleting that transfer removes it too.
    transfer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("account_transfers.id", ondelete="CASCADE"), index=True
    )
