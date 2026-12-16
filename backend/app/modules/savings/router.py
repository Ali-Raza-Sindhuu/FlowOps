from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.savings import service
from app.modules.savings.schemas import (
    AllocationIn,
    ContributionIn,
    GoalOrderIn,
    SavingsGoalIn,
    SavingsGoalPatch,
)

router = APIRouter(tags=["Savings"])


@router.get("/spaces/{space_id}/savings/summary")
def summary(space_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return service.summary(space_id, db, user)


@router.post("/spaces/{space_id}/savings/allocate")
def allocate(
    space_id: UUID,
    data: AllocationIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.allocate(space_id, data, db, user)


@router.put("/spaces/{space_id}/savings-goals/order")
def reorder_goals(
    space_id: UUID,
    data: GoalOrderIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.reorder_goals(space_id, data, db, user)


@router.get("/spaces/{space_id}/savings-goals")
def goals(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    include_archived: bool = False,
):
    return service.goals(space_id, db, user, include_archived)


@router.post("/spaces/{space_id}/savings-goals", status_code=201)
def create_goal(
    space_id: UUID,
    data: SavingsGoalIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.create_goal(space_id, data, db, user)


@router.get("/spaces/{space_id}/savings-goals/{item_id}")
def get_goal(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.get_goal(space_id, item_id, db, user)


@router.patch("/spaces/{space_id}/savings-goals/{item_id}")
def update_goal(
    space_id: UUID,
    item_id: UUID,
    data: SavingsGoalPatch,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.update_goal(space_id, item_id, data, db, user)


@router.delete("/spaces/{space_id}/savings-goals/{item_id}", status_code=204)
def archive_goal(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.archive_goal(space_id, item_id, db, user)


@router.get("/spaces/{space_id}/savings-goals/{item_id}/contributions")
def contributions(
    space_id: UUID,
    item_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    limit: int = Query(100, ge=1, le=500),
):
    return service.contributions(space_id, item_id, db, user, limit)


@router.post("/spaces/{space_id}/savings-goals/{item_id}/contributions", status_code=201)
def add_contribution(
    space_id: UUID,
    item_id: UUID,
    data: ContributionIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.add_contribution(space_id, item_id, data, db, user)


@router.delete("/spaces/{space_id}/savings-contributions/{item_id}", status_code=204)
def delete_contribution(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.delete_contribution(space_id, item_id, db, user)
