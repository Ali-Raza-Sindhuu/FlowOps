from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    icon: str | None = Field(default=None, max_length=64)
    color: str | None = Field(default=None, max_length=16)
    monthly_budget: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    sort_order: int = 0


class CategoryPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    icon: str | None = Field(default=None, max_length=64)
    color: str | None = Field(default=None, max_length=16)
    monthly_budget: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    sort_order: int | None = None


class ExpenseIn(BaseModel):
    description: str = Field(min_length=1, max_length=200)
    merchant: str | None = Field(default=None, max_length=120)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: str = Field(default="PKR", min_length=3, max_length=3)
    spent_on: date
    category_id: UUID | None = None
    account_id: UUID | None = None
    payment_method: str = "cash"
    note: str | None = None


class ExpensePatch(BaseModel):
    description: str | None = Field(default=None, min_length=1, max_length=200)
    merchant: str | None = Field(default=None, max_length=120)
    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    spent_on: date | None = None
    category_id: UUID | None = None
    account_id: UUID | None = None
    payment_method: str | None = None
    note: str | None = None
