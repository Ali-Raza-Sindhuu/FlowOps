from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.analytics import service

router = APIRouter(tags=["Analytics"])


@router.get("/dashboard/today")
def personal_dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return service.personal_dashboard(db, user)


@router.get("/spaces/{space_id}/dashboard/today")
def dashboard(space_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return service.dashboard(space_id, db, user)


@router.get("/spaces/{space_id}/analytics/summary")
def analytics(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    days: int = Query(7, ge=1, le=90),
):
    return service.analytics(space_id, db, user, days)


@router.get("/spaces/{space_id}/analytics/weekly")
def weekly_analytics(
    space_id: UUID,
    week_start: date | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.weekly_analytics(space_id, week_start, db, user)
