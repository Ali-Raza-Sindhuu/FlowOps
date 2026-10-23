from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.resources import _check_area, _check_goal, _commit, _event, _space
from app.models import Goal, Milestone, User
from app.modules.goals.schemas import GoalIn, GoalPatch, MilestoneIn


def goals(space_id: UUID, db: Session, user: User, include_archived: bool):
    _space(space_id, db, user)
    q = select(Goal).where(Goal.space_id == space_id)
    if not include_archived:
        q = q.where(Goal.archived_at.is_(None))
    return db.scalars(q.order_by(Goal.target_date, Goal.created_at.desc())).all()


def get_goal(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    goal = db.scalar(select(Goal).where(Goal.id == item_id, Goal.space_id == space_id))
    if goal is None:
        raise HTTPException(404, "Goal not found")
    return goal


def create_goal(space_id: UUID, data: GoalIn, db: Session, user: User):
    _space(space_id, db, user)
    _check_area(db, space_id, data.life_area_id)
    if data.status not in {"active", "completed", "paused"}:
        raise HTTPException(422, "Invalid goal status")
    row = Goal(id=uuid4(), space_id=space_id, **data.model_dump())
    db.add(row)
    _event(db, space_id, user.id, "goal", row.id, "created")
    _commit(db)
    db.refresh(row)
    return row


def update_goal(space_id: UUID, item_id: UUID, data: GoalPatch, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(select(Goal).where(Goal.id == item_id, Goal.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Goal not found")
    values = data.model_dump(exclude_unset=True)
    _check_area(db, space_id, values.get("life_area_id"))
    if values.get("status") not in {None, "active", "completed", "paused"}:
        raise HTTPException(422, "Invalid goal status")
    for k, v in values.items():
        setattr(row, k, v)
    _event(db, space_id, user.id, "goal", row.id, "updated")
    _commit(db)
    return row


def archive_goal(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(select(Goal).where(Goal.id == item_id, Goal.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Goal not found")
    row.archived_at = datetime.now(UTC)
    _event(db, space_id, user.id, "goal", row.id, "archived")
    _commit(db)


def milestones(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    _check_goal(db, space_id, item_id)
    return db.scalars(
        select(Milestone).where(Milestone.goal_id == item_id).order_by(Milestone.due_date)
    ).all()


def create_milestone(space_id: UUID, item_id: UUID, data: MilestoneIn, db: Session, user: User):
    _space(space_id, db, user)
    _check_goal(db, space_id, item_id)
    row = Milestone(id=uuid4(), goal_id=item_id, **data.model_dump())
    db.add(row)
    _event(db, space_id, user.id, "milestone", row.id, "created")
    _commit(db)
    db.refresh(row)
    return row


def complete_milestone(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(
        select(Milestone).join(Goal).where(Milestone.id == item_id, Goal.space_id == space_id)
    )
    if row is None:
        raise HTTPException(404, "Milestone not found")
    row.completed_at = datetime.now(UTC)
    _commit(db)
    return row
