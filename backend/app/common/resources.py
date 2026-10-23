from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import authorized_space
from app.models import ActivityEvent, Goal, LifeArea, Space, User


def _event(
    db: Session,
    space_id: UUID,
    user_id: UUID,
    entity: str,
    entity_id: UUID,
    action: str,
) -> None:
    db.add(
        ActivityEvent(
            space_id=space_id,
            user_id=user_id,
            entity_type=entity,
            entity_id=entity_id,
            action=action,
            details={},
        )
    )


def _check_area(db: Session, space_id: UUID, area_id: UUID | None) -> None:
    if (
        area_id is not None
        and db.scalar(
            select(LifeArea.id).where(LifeArea.id == area_id, LifeArea.space_id == space_id)
        )
        is None
    ):
        raise HTTPException(404, "Life area not found")


def _check_goal(db: Session, space_id: UUID, goal_id: UUID | None) -> None:
    if (
        goal_id is not None
        and db.scalar(select(Goal.id).where(Goal.id == goal_id, Goal.space_id == space_id)) is None
    ):
        raise HTTPException(404, "Goal not found")


def _space(space_id: UUID, db: Session, user: User) -> Space:
    authorized_space(space_id, user, db)
    return db.get(Space, space_id)


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Resource conflicts with existing data") from exc
    except Exception:
        db.rollback()
        raise
