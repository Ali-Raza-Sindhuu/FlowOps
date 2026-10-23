from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.goals import service
from app.modules.goals.schemas import GoalIn, GoalPatch, MilestoneIn

router = APIRouter(tags=["Goals"])


@router.get("/spaces/{space_id}/goals")
def goals(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    include_archived: bool = False,
):
    return service.goals(space_id, db, user, include_archived)


@router.get("/spaces/{space_id}/goals/{item_id}")
def get_goal(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.get_goal(space_id, item_id, db, user)


@router.post("/spaces/{space_id}/goals", status_code=201)
def create_goal(
    space_id: UUID, data: GoalIn, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.create_goal(space_id, data, db, user)


@router.patch("/spaces/{space_id}/goals/{item_id}")
def update_goal(
    space_id: UUID,
    item_id: UUID,
    data: GoalPatch,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.update_goal(space_id, item_id, data, db, user)


@router.delete("/spaces/{space_id}/goals/{item_id}", status_code=204)
def archive_goal(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.archive_goal(space_id, item_id, db, user)


@router.get("/spaces/{space_id}/goals/{item_id}/milestones")
def milestones(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.milestones(space_id, item_id, db, user)


@router.post("/spaces/{space_id}/goals/{item_id}/milestones", status_code=201)
def create_milestone(
    space_id: UUID,
    item_id: UUID,
    data: MilestoneIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.create_milestone(space_id, item_id, data, db, user)


@router.post("/spaces/{space_id}/milestones/{item_id}/complete")
def complete_milestone(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.complete_milestone(space_id, item_id, db, user)
