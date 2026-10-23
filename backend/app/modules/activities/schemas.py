from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ActivityView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    entity_type: str
    entity_id: UUID
    action: str
    details: dict
    created_at: datetime
