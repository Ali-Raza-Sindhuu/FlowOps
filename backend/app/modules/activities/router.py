from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.resources import _space
from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.activities.schemas import ActivityView
from app.modules.activities.service import list_activity

router = APIRouter(tags=["Activities"])


@router.get("/spaces/{space_id}/activities", response_model=list[ActivityView])
def activity_history(
    space_id: UUID,
    since: datetime | None = None,
    entity_type: str | None = Query(default=None, max_length=32),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    _space(space_id, db, user)
    return list_activity(db, space_id, since, entity_type, limit, offset)
