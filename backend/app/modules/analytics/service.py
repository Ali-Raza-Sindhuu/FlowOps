from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.common.resources import _space
from app.models import ActivityEvent, Goal, Habit, HabitLog, ScheduleEntry, Task, User
from app.modules.spaces.service import get_personal_space


def personal_dashboard(db: Session, user: User):
    space = get_personal_space(db, user)
    return dashboard(space.id, db, user)


def dashboard(space_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    try:
        tz = ZoneInfo(user.timezone)
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(422, "Invalid user timezone") from exc
    today = datetime.now(tz).date()
    start = datetime.combine(today, time.min, tzinfo=tz)
    end = start + timedelta(days=1)
    now = datetime.now(UTC)
    task_rows = db.scalars(
        select(Task)
        .where(
            Task.space_id == space_id,
            Task.status.not_in(["completed", "cancelled"]),
            Task.due_at < end.astimezone(UTC),
        )
        .order_by(Task.due_at)
    ).all()
    sched = db.scalars(
        select(ScheduleEntry)
        .where(
            ScheduleEntry.space_id == space_id,
            ScheduleEntry.starts_at >= start.astimezone(UTC),
            ScheduleEntry.starts_at < end.astimezone(UTC),
        )
        .order_by(ScheduleEntry.starts_at)
    ).all()
    hs = db.scalars(
        select(Habit).where(Habit.space_id == space_id, Habit.archived_at.is_(None))
    ).all()
    hs = [habit for habit in hs if habit.recurrence == "daily" or today.weekday() in habit.weekdays]
    logs = db.scalars(
        select(HabitLog).join(Habit).where(Habit.space_id == space_id, HabitLog.local_date == today)
    ).all()
    completed = db.scalars(
        select(Task).where(
            Task.space_id == space_id,
            Task.completed_at >= start.astimezone(UTC),
            Task.completed_at < end.astimezone(UTC),
        )
    ).all()
    active_goals = db.scalars(
        select(Goal)
        .where(Goal.space_id == space_id, Goal.archived_at.is_(None), Goal.status == "active")
        .order_by(Goal.target_date)
        .limit(5)
    ).all()
    return {
        "date": today.isoformat(),
        "tasks": task_rows,
        "overdue_tasks": [x for x in task_rows if x.due_at and x.due_at < now],
        "scheduled": sched,
        "habits": hs,
        "habit_logs": logs,
        "completed_tasks": completed,
        "goal_highlights": [
            {
                "id": str(g.id),
                "title": g.title,
                "progress": round(g.current_value / g.target_value, 4) if g.target_value else None,
                "target_date": g.target_date,
            }
            for g in active_goals
        ],
        "summary": {
            "tasks_due": len(task_rows),
            "tasks_completed": len(completed),
            "habits_completed": sum((x.status == "completed" for x in logs)),
            "habits_scheduled": len(hs),
        },
    }


def analytics(space_id: UUID, db: Session, user: User, days: int):
    _space(space_id, db, user)
    since = datetime.now(UTC) - timedelta(days=days)
    total = (
        db.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.space_id == space_id, Task.created_at >= since)
        )
        or 0
    )
    complete = (
        db.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.space_id == space_id, Task.completed_at >= since)
        )
        or 0
    )
    activity = db.scalars(
        select(ActivityEvent)
        .where(ActivityEvent.space_id == space_id, ActivityEvent.created_at >= since)
        .order_by(ActivityEvent.created_at.desc())
        .limit(100)
    ).all()
    goals = db.scalars(
        select(Goal).where(Goal.space_id == space_id, Goal.archived_at.is_(None))
    ).all()
    return {
        "days": days,
        "tasks_created": total,
        "tasks_completed": complete,
        "task_completion_rate": round(complete / total, 4) if total else 0,
        "goal_progress": [
            {
                "goal_id": str(g.id),
                "title": g.title,
                "progress": round(g.current_value / g.target_value, 4) if g.target_value else None,
            }
            for g in goals
        ],
        "activity": activity,
    }


def weekly_analytics(space_id: UUID, week_start: date | None, db: Session, user: User):
    _space(space_id, db, user)
    try:
        timezone = ZoneInfo(user.timezone)
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(422, "Invalid user timezone") from exc
    local_today = datetime.now(timezone).date()
    first_day = week_start or local_today - timedelta(days=local_today.weekday())
    days = [first_day + timedelta(days=index) for index in range(7)]
    daily = []
    for day in days:
        start = datetime.combine(day, time.min, tzinfo=timezone).astimezone(UTC)
        end = (datetime.combine(day, time.min, tzinfo=timezone) + timedelta(days=1)).astimezone(UTC)
        daily.append(
            {
                "date": day.isoformat(),
                "tasks_completed": db.scalar(
                    select(func.count())
                    .select_from(Task)
                    .where(
                        Task.space_id == space_id,
                        Task.completed_at >= start,
                        Task.completed_at < end,
                    )
                )
                or 0,
            }
        )
    active_habits = db.scalars(
        select(Habit).where(Habit.space_id == space_id, Habit.archived_at.is_(None))
    ).all()
    logs = db.scalars(
        select(HabitLog)
        .join(Habit)
        .where(
            Habit.space_id == space_id,
            HabitLog.local_date >= first_day,
            HabitLog.local_date < first_day + timedelta(days=7),
        )
    ).all()
    completed = sum((log.status == "completed" for log in logs))
    scheduled = sum(
        (
            1
            for habit in active_habits
            for day in days
            if habit.recurrence == "daily" or day.weekday() in habit.weekdays
        )
    )
    goals = db.scalars(
        select(Goal).where(Goal.space_id == space_id, Goal.archived_at.is_(None))
    ).all()
    return {
        "week_start": first_day.isoformat(),
        "days": daily,
        "tasks_completed": sum((day["tasks_completed"] for day in daily)),
        "habit_check_ins_completed": completed,
        "habit_occurrences_scheduled": scheduled,
        "habit_consistency": round(completed / scheduled, 4) if scheduled else 0,
        "goal_progress": [
            {
                "goal_id": str(goal.id),
                "title": goal.title,
                "progress": round(goal.current_value / goal.target_value, 4)
                if goal.target_value
                else None,
            }
            for goal in goals
        ],
    }
