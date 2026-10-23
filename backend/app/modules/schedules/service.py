from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.resources import _commit, _event, _space
from app.models import ScheduleEntry, Task, User
from app.modules.schedules.schemas import ScheduleIn, SchedulePatch


def create_schedule(space_id: UUID, data: ScheduleIn, db: Session, user: User):
    _space(space_id, db, user)
    if (
        data.task_id
        and db.scalar(select(Task.id).where(Task.id == data.task_id, Task.space_id == space_id))
        is None
    ):
        raise HTTPException(404, "Task not found")
    try:
        ZoneInfo(data.timezone)
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(422, "Invalid timezone") from exc
    row = ScheduleEntry(id=uuid4(), space_id=space_id, **data.model_dump())
    db.add(row)
    _event(db, space_id, user.id, "schedule", row.id, "created")
    _commit(db)
    db.refresh(row)
    return row


def schedules(space_id: UUID, db: Session, user: User, start: datetime, end: datetime):
    _space(space_id, db, user)
    if start.tzinfo is None or end.tzinfo is None or end <= start:
        raise HTTPException(422, "Provide a valid timezone-aware range")
    return db.scalars(
        select(ScheduleEntry)
        .where(
            ScheduleEntry.space_id == space_id,
            ScheduleEntry.starts_at < end,
            ScheduleEntry.ends_at > start,
        )
        .order_by(ScheduleEntry.starts_at)
    ).all()


def schedule_view(space_id: UUID, view: str, on: date, db: Session, user: User):
    _space(space_id, db, user)
    if view not in {"daily", "weekly", "monthly"}:
        raise HTTPException(422, "view must be daily, weekly, or monthly")
    try:
        timezone = ZoneInfo(user.timezone)
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(422, "Invalid user timezone") from exc
    if view == "daily":
        first_day = on
        next_day = on + timedelta(days=1)
    elif view == "weekly":
        first_day = on - timedelta(days=on.weekday())
        next_day = first_day + timedelta(days=7)
    else:
        first_day = on.replace(day=1)
        next_day = (
            first_day.replace(year=first_day.year + 1, month=1)
            if first_day.month == 12
            else first_day.replace(month=first_day.month + 1)
        )
    start = datetime.combine(first_day, datetime.min.time(), tzinfo=timezone)
    end = datetime.combine(next_day, datetime.min.time(), tzinfo=timezone)
    return db.scalars(
        select(ScheduleEntry)
        .where(
            ScheduleEntry.space_id == space_id,
            ScheduleEntry.starts_at < end.astimezone(UTC),
            ScheduleEntry.ends_at > start.astimezone(UTC),
        )
        .order_by(ScheduleEntry.starts_at)
    ).all()


def update_schedule(space_id: UUID, item_id: UUID, data: SchedulePatch, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(
        select(ScheduleEntry).where(ScheduleEntry.id == item_id, ScheduleEntry.space_id == space_id)
    )
    if row is None:
        raise HTTPException(404, "Schedule entry not found")
    values = data.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(422, "Provide at least one field")
    task_id = values.get("task_id", row.task_id)
    if (
        task_id
        and db.scalar(select(Task.id).where(Task.id == task_id, Task.space_id == space_id)) is None
    ):
        raise HTTPException(404, "Task not found")
    starts_at = values.get("starts_at", row.starts_at)
    ends_at = values.get("ends_at", row.ends_at)
    if ends_at <= starts_at:
        raise HTTPException(422, "ends_at must follow starts_at")
    if "timezone" in values:
        try:
            ZoneInfo(values["timezone"])
        except ZoneInfoNotFoundError as exc:
            raise HTTPException(422, "Invalid timezone") from exc
    for key, value in values.items():
        setattr(row, key, value)
    _event(db, space_id, user.id, "schedule", row.id, "updated")
    _commit(db)
    return row


def delete_schedule(space_id: UUID, item_id: UUID, db: Session, user: User) -> None:
    _space(space_id, db, user)
    row = db.scalar(
        select(ScheduleEntry).where(ScheduleEntry.id == item_id, ScheduleEntry.space_id == space_id)
    )
    if row is None:
        raise HTTPException(404, "Schedule entry not found")
    db.delete(row)
    _event(db, space_id, user.id, "schedule", row.id, "deleted")
    _commit(db)
