from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class IncomeIn(BaseModel):
    source: str = Field(min_length=1, max_length=120)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: str = Field(default="PKR", min_length=3, max_length=3)
    received_on: date
    frequency: str = "one_time"
    account_id: UUID | None = None
    note: str | None = None


class IncomePatch(BaseModel):
    source: str | None = Field(default=None, min_length=1, max_length=120)
    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    received_on: date | None = None
    frequency: str | None = None
    account_id: UUID | None = None
    note: str | None = None
