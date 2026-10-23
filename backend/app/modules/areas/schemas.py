from uuid import UUID

from pydantic import BaseModel, Field


class AreaIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=100)
    icon: str | None = Field(default=None, max_length=64)
    sort_order: int = 0


class AreaPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    slug: str | None = Field(default=None, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=100)
    icon: str | None = Field(default=None, max_length=64)
    sort_order: int | None = None


class AreaReorder(BaseModel):
    area_ids: list[UUID] = Field(min_length=1)
