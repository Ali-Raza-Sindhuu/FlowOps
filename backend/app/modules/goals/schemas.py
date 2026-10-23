from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field


class GoalIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    life_area_id: UUID | None = None
    status: str = "active"
    target_date: date | None = None
    target_value: float | None = Field(default=None, gt=0)
    current_value: float = Field(default=0, ge=0)
    unit: str | None = Field(default=None, max_length=32)


class GoalPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    life_area_id: UUID | None = None
    status: str | None = None
    target_date: date | None = None
    target_value: float | None = Field(default=None, gt=0)
    current_value: float | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, max_length=32)


class MilestoneIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    due_date: date | None = None
