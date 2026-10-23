from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ActivityEvent


def list_activity(
    db: Session,
    space_id: UUID,
    since: datetime | None,
    entity_type: str | None,
    limit: int,
    offset: int,
) -> list[ActivityEvent]:
    query = select(ActivityEvent).where(ActivityEvent.space_id == space_id)
    if since is not None:
        query = query.where(ActivityEvent.created_at >= since)
    if entity_type is not None:
        query = query.where(ActivityEvent.entity_type == entity_type)
    return list(
        db.scalars(
            query.order_by(ActivityEvent.created_at.desc()).limit(limit).offset(offset)
        ).all()
    )
