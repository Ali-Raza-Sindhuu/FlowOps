from uuid import UUID

from pydantic import BaseModel, ConfigDict


class SpaceView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    kind: str
