from datetime import date
from decimal import Decimal

from uuid import UUID

from pydantic import BaseModel, Field


class SavingsGoalIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    kind: str = "goal"
    note: str | None = None
    target_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: str = Field(default="PKR", min_length=3, max_length=3)
    target_date: date | None = None
    status: str = "active"
    icon: str | None = Field(default=None, max_length=64)
    color: str | None = Field(default=None, max_length=16)
    sort_order: int = 0


class SavingsGoalPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    kind: str | None = None
    note: str | None = None
    target_amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    target_date: date | None = None
    status: str | None = None
    icon: str | None = Field(default=None, max_length=64)
    color: str | None = Field(default=None, max_length=16)
    sort_order: int | None = None


class ContributionIn(BaseModel):
    amount: Decimal = Field(max_digits=12, decimal_places=2)
    happened_on: date
    note: str | None = None


class AllocationIn(BaseModel):
    """Money to put into savings: split across active goals in priority order."""

    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    happened_on: date
    # Where the money comes from and the savings wallet it goes to. With both, a transfer is
    # recorded so the two balances move; with only the wallet, the money is already there.
    from_account_id: UUID | None = None
    to_account_id: UUID | None = None
    note: str | None = Field(default=None, max_length=200)
    # Only work out the split, without saving anything.
    preview: bool = False


class GoalOrderIn(BaseModel):
    """Goal ids from highest priority to lowest."""

    ids: list[UUID] = Field(min_length=1, max_length=200)
