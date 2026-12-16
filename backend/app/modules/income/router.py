from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.income import service
from app.modules.income.schemas import IncomeIn, IncomePatch

router = APIRouter(tags=["Income"])


@router.get("/spaces/{space_id}/income/summary")
def summary(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    date_from: date | None = Query(default=None, alias="from"),
    date_to: date | None = Query(default=None, alias="to"),
):
    return service.summary(space_id, db, user, date_from, date_to)


@router.get("/spaces/{space_id}/income")
def incomes(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    date_from: date | None = Query(default=None, alias="from"),
    date_to: date | None = Query(default=None, alias="to"),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    return service.incomes(space_id, db, user, date_from, date_to, limit, offset)


@router.post("/spaces/{space_id}/income", status_code=201)
def create_income(
    space_id: UUID,
    data: IncomeIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.create_income(space_id, data, db, user)


@router.patch("/spaces/{space_id}/income/{item_id}")
def update_income(
    space_id: UUID,
    item_id: UUID,
    data: IncomePatch,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.update_income(space_id, item_id, data, db, user)


@router.delete("/spaces/{space_id}/income/{item_id}", status_code=204)
def delete_income(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.delete_income(space_id, item_id, db, user)
