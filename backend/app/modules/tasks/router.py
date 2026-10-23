from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.tasks import service
from app.modules.tasks.schemas import TaskIn, TaskPatch

router = APIRouter(tags=["Tasks"])


@router.get("/spaces/{space_id}/tasks")
def tasks(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status_filter: str | None = Query(None, alias="status"),
    due_before: datetime | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    sort: str = "due_at",
):
    return service.tasks(space_id, db, user, status_filter, due_before, limit, offset, sort)


@router.get("/spaces/{space_id}/tasks/overdue")
def overdue_tasks(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    limit: int = Query(default=50, ge=1, le=200),
):
    return service.overdue_tasks(space_id, db, user, limit)


@router.get("/spaces/{space_id}/tasks/upcoming")
def upcoming_tasks(
    space_id: UUID,
    days: int = Query(default=7, ge=1, le=90),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.upcoming_tasks(space_id, days, db, user)


@router.get("/spaces/{space_id}/tasks/{item_id}")
def get_task(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.get_task(space_id, item_id, db, user)


@router.post("/spaces/{space_id}/tasks", status_code=201)
def create_task(
    space_id: UUID, data: TaskIn, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.create_task(space_id, data, db, user)


@router.patch("/spaces/{space_id}/tasks/{item_id}")
def update_task(
    space_id: UUID,
    item_id: UUID,
    data: TaskPatch,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.update_task(space_id, item_id, data, db, user)


@router.post("/spaces/{space_id}/tasks/{item_id}/{action}")
def task_action(
    space_id: UUID,
    item_id: UUID,
    action: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.task_action(space_id, item_id, action, db, user)


@router.delete("/spaces/{space_id}/tasks/{item_id}", status_code=204)
def delete_task(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.delete_task(space_id, item_id, db, user)
