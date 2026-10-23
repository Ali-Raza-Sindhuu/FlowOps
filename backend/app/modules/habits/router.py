from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.habits import service
from app.modules.habits.schemas import CheckIn, HabitIn, HabitPatch

router = APIRouter(tags=["Habits"])


@router.get("/spaces/{space_id}/habits")
def habits(space_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return service.habits(space_id, db, user)


@router.get("/spaces/{space_id}/habits/{item_id}")
def get_habit(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.get_habit(space_id, item_id, db, user)


@router.post("/spaces/{space_id}/habits", status_code=201)
def create_habit(
    space_id: UUID, data: HabitIn, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.create_habit(space_id, data, db, user)


@router.patch("/spaces/{space_id}/habits/{item_id}")
def update_habit(
    space_id: UUID,
    item_id: UUID,
    data: HabitPatch,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.update_habit(space_id, item_id, data, db, user)


@router.delete("/spaces/{space_id}/habits/{item_id}", status_code=204)
def archive_habit(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.archive_habit(space_id, item_id, db, user)


@router.post("/spaces/{space_id}/habits/{item_id}/check-ins", status_code=201)
def habit_checkin(
    space_id: UUID,
    item_id: UUID,
    data: CheckIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.habit_checkin(space_id, item_id, data, db, user)


@router.get("/spaces/{space_id}/habits/{item_id}/check-ins")
def habit_history(
    space_id: UUID,
    item_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    since: date | None = None,
):
    return service.habit_history(space_id, item_id, db, user, since)


@router.get("/spaces/{space_id}/habits/{item_id}/stats")
def habit_stats(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.habit_stats(space_id, item_id, db, user)
