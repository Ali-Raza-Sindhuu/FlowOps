from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=250)
    description: str | None = None
    life_area_id: UUID | None = None
    goal_id: UUID | None = None
    status: str = "todo"
    priority: int = Field(default=2, ge=1, le=4)
    due_at: datetime | None = None


class TaskPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=250)
    description: str | None = None
    life_area_id: UUID | None = None
    goal_id: UUID | None = None
    status: str | None = None
    priority: int | None = Field(default=None, ge=1, le=4)
    due_at: datetime | None = None
