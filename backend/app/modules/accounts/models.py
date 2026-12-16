import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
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

ACCOUNT_KINDS = ("bank", "wallet", "cash")


class Account(TimestampMixin, Base):
    """A place money is kept: a bank account, a mobile wallet (NayaPay, SadaPay) or cash."""

    __tablename__ = "accounts"
    __table_args__ = (
        CheckConstraint("kind IN ('bank', 'wallet', 'cash')", name="ck_accounts_kind"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    space_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("spaces.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    kind: Mapped[str] = mapped_column(
        String(16), default="bank", server_default="bank", nullable=False
    )
    color: Mapped[str | None] = mapped_column(String(16))
    # Money that was already in the account before tracking started ("previous savings").
    opening_balance: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=0, server_default=text("0"), nullable=False
    )
    opening_date: Mapped[date | None] = mapped_column(Date)
    note: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0"), nullable=False
    )
    # A savings wallet is where money set aside for savings goals is kept.
    is_savings: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false"), nullable=False
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AccountTransfer(TimestampMixin, Base):
    """Money moved from one account to another, e.g. NayaPay to Meezan Bank."""

    __tablename__ = "account_transfers"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_account_transfers_amount"),
        CheckConstraint("from_account_id <> to_account_id", name="ck_account_transfers_distinct"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    space_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("spaces.id", ondelete="CASCADE"), index=True
    )
    from_account_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE"), index=True
    )
    to_account_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE"), index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    happened_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    note: Mapped[str | None] = mapped_column(Text)
