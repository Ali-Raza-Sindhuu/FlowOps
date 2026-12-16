import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import TimestampMixin
from app.core.base import Base

FREQUENCIES = ("one_time", "daily", "weekly", "monthly")


class Income(TimestampMixin, Base):
    """Money received: pocket money, an allowance, a gift, freelance pay."""

    __tablename__ = "incomes"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_incomes_amount"),
        CheckConstraint(
            "frequency IN ('one_time', 'daily', 'weekly', 'monthly')",
            name="ck_incomes_frequency",
        ),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    space_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("spaces.id", ondelete="CASCADE"), index=True
    )
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("accounts.id", ondelete="SET NULL"), index=True
    )
    source: Mapped[str] = mapped_column(String(120), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(
        String(3), default="PKR", server_default="PKR", nullable=False
    )
    received_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    frequency: Mapped[str] = mapped_column(
        String(16), default="one_time", server_default="one_time", nullable=False
    )
    note: Mapped[str | None] = mapped_column(Text)
