from datetime import date, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.schedules import service
from app.modules.schedules.schemas import ScheduleIn, SchedulePatch

router = APIRouter(tags=["Schedules"])


@router.post("/spaces/{space_id}/schedule", status_code=201)
def create_schedule(
    space_id: UUID,
    data: ScheduleIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.create_schedule(space_id, data, db, user)


@router.patch("/spaces/{space_id}/schedule/{item_id}")
def update_schedule(
    space_id: UUID,
    item_id: UUID,
    data: SchedulePatch,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.update_schedule(space_id, item_id, data, db, user)


@router.delete("/spaces/{space_id}/schedule/{item_id}", status_code=204)
def delete_schedule(
    space_id: UUID,
    item_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    service.delete_schedule(space_id, item_id, db, user)


@router.get("/spaces/{space_id}/schedule")
def schedules(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    start: datetime = Query(...),
    end: datetime = Query(...),
):
    return service.schedules(space_id, db, user, start, end)


@router.get("/spaces/{space_id}/schedule/views/{view}")
def schedule_view(
    space_id: UUID,
    view: str,
    on: date = Query(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.schedule_view(space_id, view, on, db, user)
