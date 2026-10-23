from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.resources import _check_area, _commit, _event, _space
from app.models import Habit, HabitLog, User
from app.modules.habits.schemas import CheckIn, HabitIn, HabitPatch


def habits(space_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    return db.scalars(
        select(Habit)
        .where(Habit.space_id == space_id, Habit.archived_at.is_(None))
        .order_by(Habit.created_at)
    ).all()


def get_habit(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    habit = db.scalar(select(Habit).where(Habit.id == item_id, Habit.space_id == space_id))
    if habit is None:
        raise HTTPException(404, "Habit not found")
    return habit


def create_habit(space_id: UUID, data: HabitIn, db: Session, user: User):
    _space(space_id, db, user)
    _check_area(db, space_id, data.life_area_id)
    row = Habit(id=uuid4(), space_id=space_id, **data.model_dump())
    db.add(row)
    _event(db, space_id, user.id, "habit", row.id, "created")
    _commit(db)
    db.refresh(row)
    return row


def update_habit(space_id: UUID, item_id: UUID, data: HabitPatch, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(
        select(Habit).where(
            Habit.id == item_id, Habit.space_id == space_id, Habit.archived_at.is_(None)
        )
    )
    if row is None:
        raise HTTPException(404, "Habit not found")
    values = data.model_dump(exclude_unset=True)
    _check_area(db, space_id, values.get("life_area_id"))
    for k, v in values.items():
        setattr(row, k, v)
    _event(db, space_id, user.id, "habit", row.id, "updated")
    _commit(db)
    return row


def archive_habit(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(select(Habit).where(Habit.id == item_id, Habit.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Habit not found")
    row.archived_at = datetime.now(UTC)
    _event(db, space_id, user.id, "habit", row.id, "archived")
    _commit(db)


def habit_checkin(space_id: UUID, item_id: UUID, data: CheckIn, db: Session, user: User):
    _space(space_id, db, user)
    habit = db.scalar(
        select(Habit).where(
            Habit.id == item_id, Habit.space_id == space_id, Habit.archived_at.is_(None)
        )
    )
    if habit is None:
        raise HTTPException(404, "Habit not found")
    try:
        local_day = data.local_date or datetime.now(ZoneInfo(user.timezone)).date()
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(422, "Invalid user timezone") from exc
    if habit.recurrence == "weekly" and local_day.weekday() not in habit.weekdays:
        raise HTTPException(422, "This habit is not scheduled for that day")
    row = HabitLog(habit_id=habit.id, local_date=local_day, status=data.status, note=data.note)
    db.add(row)
    _event(db, space_id, user.id, "habit", habit.id, "check_in")
    _commit(db)
    db.refresh(row)
    return row


def habit_history(space_id: UUID, item_id: UUID, db: Session, user: User, since: date | None):
    _space(space_id, db, user)
    habit = db.scalar(select(Habit).where(Habit.id == item_id, Habit.space_id == space_id))
    if habit is None:
        raise HTTPException(404, "Habit not found")
    q = select(HabitLog).where(HabitLog.habit_id == item_id)
    if since:
        q = q.where(HabitLog.local_date >= since)
    return db.scalars(q.order_by(HabitLog.local_date.desc()).limit(366)).all()


def habit_stats(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    habit = db.scalar(select(Habit).where(Habit.id == item_id, Habit.space_id == space_id))
    if habit is None:
        raise HTTPException(404, "Habit not found")
    logs = db.scalars(
        select(HabitLog).where(HabitLog.habit_id == item_id).order_by(HabitLog.local_date.desc())
    ).all()
    done = {x.local_date for x in logs if x.status == "completed"}
    today = datetime.now(ZoneInfo(user.timezone)).date()

    def scheduled(day: date) -> bool:
        return habit.recurrence == "daily" or day.weekday() in habit.weekdays

    cursor = today if scheduled(today) and today in done else today - timedelta(days=1)
    while not scheduled(cursor):
        cursor -= timedelta(days=1)
    streak = 0
    while cursor in done:
        streak += 1
        cursor -= timedelta(days=1)
        while not scheduled(cursor):
            cursor -= timedelta(days=1)
    since = today - timedelta(days=29)
    eligible_days = sum((1 for offset in range(30) if scheduled(since + timedelta(days=offset))))
    completed_recently = sum((1 for day in done if since <= day <= today))
    return {
        "completed_count": len(done),
        "check_in_count": len(logs),
        "completion_rate": round(completed_recently / max(eligible_days, 1), 4),
        "current_streak": streak,
    }
