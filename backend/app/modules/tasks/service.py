from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.resources import _check_area, _check_goal, _commit, _event, _space
from app.models import Task, User
from app.modules.tasks.schemas import TaskIn, TaskPatch


def tasks(
    space_id: UUID,
    db: Session,
    user: User,
    status_filter: str | None,
    due_before: datetime | None,
    limit: int,
    offset: int,
    sort: str,
):
    _space(space_id, db, user)
    q = select(Task).where(Task.space_id == space_id)
    if status_filter:
        q = q.where(Task.status == status_filter)
    if due_before:
        q = q.where(Task.due_at <= due_before)
    order = (
        Task.priority.desc()
        if sort == "priority"
        else Task.created_at.desc()
        if sort == "created_at"
        else Task.due_at.asc().nulls_last()
    )
    return db.scalars(q.order_by(order).limit(limit).offset(offset)).all()


def overdue_tasks(space_id: UUID, db: Session, user: User, limit: int):
    _space(space_id, db, user)
    return db.scalars(
        select(Task)
        .where(
            Task.space_id == space_id,
            Task.status.not_in(["completed", "cancelled"]),
            Task.due_at < datetime.now(UTC),
        )
        .order_by(Task.due_at)
        .limit(limit)
    ).all()


def upcoming_tasks(space_id: UUID, days: int, db: Session, user: User):
    _space(space_id, db, user)
    now = datetime.now(UTC)
    return db.scalars(
        select(Task)
        .where(
            Task.space_id == space_id,
            Task.status.not_in(["completed", "cancelled"]),
            Task.due_at >= now,
            Task.due_at < now + timedelta(days=days),
        )
        .order_by(Task.due_at)
    ).all()


def get_task(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    task = db.scalar(select(Task).where(Task.id == item_id, Task.space_id == space_id))
    if task is None:
        raise HTTPException(404, "Task not found")
    return task


def create_task(space_id: UUID, data: TaskIn, db: Session, user: User):
    _space(space_id, db, user)
    _check_area(db, space_id, data.life_area_id)
    _check_goal(db, space_id, data.goal_id)
    if data.status not in {"todo", "in_progress", "completed", "cancelled"}:
        raise HTTPException(422, "Invalid task status")
    row = Task(id=uuid4(), space_id=space_id, **data.model_dump())
    db.add(row)
    _event(db, space_id, user.id, "task", row.id, "created")
    _commit(db)
    db.refresh(row)
    return row


def update_task(space_id: UUID, item_id: UUID, data: TaskPatch, db: Session, user: User):
    _space(space_id, db, user)
    values = data.model_dump(exclude_unset=True)
    _check_area(db, space_id, values.get("life_area_id"))
    _check_goal(db, space_id, values.get("goal_id"))
    row = db.scalar(select(Task).where(Task.id == item_id, Task.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Task not found")
    if not values:
        raise HTTPException(422, "Provide at least one field")
    if values.get("status") not in {None, "todo", "in_progress", "completed", "cancelled"}:
        raise HTTPException(422, "Invalid task status")
    for k, v in values.items():
        setattr(row, k, v)
    row.completed_at = datetime.now(UTC) if row.status == "completed" else None
    _event(db, space_id, user.id, "task", row.id, "updated")
    _commit(db)
    return row


def task_action(space_id: UUID, item_id: UUID, action: str, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(select(Task).where(Task.id == item_id, Task.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Task not found")
    if action == "complete":
        row.status = "completed"
        row.completed_at = datetime.now(UTC)
    elif action == "reopen":
        row.status = "todo"
        row.completed_at = None
    else:
        raise HTTPException(404, "Unknown task action")
    _event(db, space_id, user.id, "task", row.id, action)
    _commit(db)
    return row


def delete_task(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(select(Task).where(Task.id == item_id, Task.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Task not found")
    db.delete(row)
    _event(db, space_id, user.id, "task", item_id, "deleted")
    _commit(db)
