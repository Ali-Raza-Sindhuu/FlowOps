from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class HabitIn(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    life_area_id: UUID | None = None
    recurrence: str = "daily"
    weekdays: list[int] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_rule(self):
        if self.recurrence not in {"daily", "weekly"} or any(
            day < 0 or day > 6 for day in self.weekdays
        ):
            raise ValueError("recurrence must be daily or weekly and weekdays must be 0 through 6")
        if self.recurrence == "weekly" and not self.weekdays:
            raise ValueError("weekly habits require at least one weekday")
        return self


class HabitPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    life_area_id: UUID | None = None
    recurrence: str | None = None
    weekdays: list[int] | None = None


class CheckIn(BaseModel):
    local_date: date | None = None
    status: str = "completed"
    note: str | None = None

    @model_validator(mode="after")
    def valid_status(self):
        if self.status not in {"completed", "skipped"}:
            raise ValueError("status must be completed or skipped")
        return self
