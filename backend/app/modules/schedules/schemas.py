from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class ScheduleIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    task_id: UUID | None = None
    starts_at: datetime
    ends_at: datetime
    timezone: str = "UTC"
    notes: str | None = None

    @model_validator(mode="after")
    def times_valid(self):
        if (
            self.starts_at.tzinfo is None
            or self.ends_at.tzinfo is None
            or self.ends_at <= self.starts_at
        ):
            raise ValueError("start and end must be timezone-aware, and end must follow start")
        return self


class SchedulePatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    task_id: UUID | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    timezone: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def valid_partial_range(self):
        if self.starts_at is not None and self.starts_at.tzinfo is None:
            raise ValueError("starts_at must be timezone-aware")
        if self.ends_at is not None and self.ends_at.tzinfo is None:
            raise ValueError("ends_at must be timezone-aware")
        if (
            self.starts_at is not None
            and self.ends_at is not None
            and self.ends_at <= self.starts_at
        ):
            raise ValueError("ends_at must follow starts_at")
        return self
