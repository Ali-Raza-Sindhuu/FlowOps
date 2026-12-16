import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import TimestampMixin
from app.core.base import Base


class Notification(TimestampMixin, Base):
    """Something for the person to look at, such as the nightly suggestion to move money to savings."""

    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint("kind IN ('sweep')", name="ck_notifications_kind"),
        # One nightly sweep per day.
        UniqueConstraint("space_id", "kind", "day", name="uq_notifications_space_kind_day"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    space_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("spaces.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    # The day it is for, in the person's own time zone.
    day: Mapped[date] = mapped_column(Date, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str | None] = mapped_column(Text)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class NotificationAction(TimestampMixin, Base):
    """One step a notification asks to confirm: move an amount from one account to another."""

    __tablename__ = "notification_actions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'done', 'dismissed', 'expired')", name="ck_notification_actions_status"
        ),
        CheckConstraint("amount > 0", name="ck_notification_actions_amount"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    notification_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("notifications.id", ondelete="CASCADE"), index=True
    )
    from_account_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE"), index=True
    )
    to_account_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE"), index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), default="pending", server_default="pending", nullable=False
    )
    # The transfer made when it was confirmed.
    transfer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("account_transfers.id", ondelete="SET NULL")
    )
