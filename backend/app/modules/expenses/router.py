from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.expenses import service
from app.modules.expenses.schemas import CategoryIn, CategoryPatch, ExpenseIn, ExpensePatch

router = APIRouter(tags=["Expenses"])


@router.get("/spaces/{space_id}/expense-categories")
def categories(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    include_archived: bool = False,
):
    return service.categories(space_id, db, user, include_archived)


@router.post("/spaces/{space_id}/expense-categories", status_code=201)
def create_category(
    space_id: UUID,
    data: CategoryIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.create_category(space_id, data, db, user)


@router.patch("/spaces/{space_id}/expense-categories/{item_id}")
def update_category(
    space_id: UUID,
    item_id: UUID,
    data: CategoryPatch,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.update_category(space_id, item_id, data, db, user)


@router.delete("/spaces/{space_id}/expense-categories/{item_id}", status_code=204)
def archive_category(
    space_id: UUID,
    item_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.archive_category(space_id, item_id, db, user)


@router.get("/spaces/{space_id}/expenses/summary")
def summary(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    date_from: date | None = Query(default=None, alias="from"),
    date_to: date | None = Query(default=None, alias="to"),
):
    return service.summary(space_id, db, user, date_from, date_to)


@router.get("/spaces/{space_id}/expenses")
def expenses(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    date_from: date | None = Query(default=None, alias="from"),
    date_to: date | None = Query(default=None, alias="to"),
    category_id: UUID | None = None,
    search: str | None = Query(default=None, max_length=200),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    return service.expenses(
        space_id, db, user, date_from, date_to, category_id, search, limit, offset
    )


@router.post("/spaces/{space_id}/expenses", status_code=201)
def create_expense(
    space_id: UUID,
    data: ExpenseIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.create_expense(space_id, data, db, user)


@router.get("/spaces/{space_id}/expenses/{item_id}")
def get_expense(
    space_id: UUID,
    item_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.get_expense(space_id, item_id, db, user)


@router.patch("/spaces/{space_id}/expenses/{item_id}")
def update_expense(
    space_id: UUID,
    item_id: UUID,
    data: ExpensePatch,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.update_expense(space_id, item_id, data, db, user)


@router.delete("/spaces/{space_id}/expenses/{item_id}", status_code=204)
def delete_expense(
    space_id: UUID,
    item_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.delete_expense(space_id, item_id, db, user)
