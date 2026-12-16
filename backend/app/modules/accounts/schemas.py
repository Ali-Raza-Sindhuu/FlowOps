from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class AccountIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    kind: str = "bank"
    color: str | None = Field(default=None, max_length=16)
    opening_balance: Decimal = Field(default=Decimal(0), ge=0, max_digits=12, decimal_places=2)
    opening_date: date | None = None
    note: str | None = None
    sort_order: int = 0
    is_savings: bool = False


class AccountPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    kind: str | None = None
    color: str | None = Field(default=None, max_length=16)
    opening_balance: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    opening_date: date | None = None
    note: str | None = None
    sort_order: int | None = None
    is_savings: bool | None = None


class TransferIn(BaseModel):
    from_account_id: UUID
    to_account_id: UUID
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    happened_on: date
    note: str | None = None
