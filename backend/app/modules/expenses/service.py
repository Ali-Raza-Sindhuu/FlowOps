import re
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.common.resources import _commit, _space
from app.models import Expense, ExpenseCategory, User
from app.modules.accounts.service import check_account
from app.modules.expenses.models import PAYMENT_METHODS
from app.modules.expenses.schemas import CategoryIn, CategoryPatch, ExpenseIn, ExpensePatch


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return (slug or "category")[:80]


def _money(value: Decimal | float | int | None) -> float:
    return round(float(value or 0), 2)


def _check_category(db: Session, space_id: UUID, category_id: UUID | None) -> None:
    if (
        category_id is not None
        and db.scalar(
            select(ExpenseCategory.id).where(
                ExpenseCategory.id == category_id, ExpenseCategory.space_id == space_id
            )
        )
        is None
    ):
        raise HTTPException(404, "Expense category not found")


def _check_payment_method(method: str | None) -> None:
    if method is not None and method not in PAYMENT_METHODS:
        raise HTTPException(422, "Invalid payment method")


def _unique_slug(db: Session, space_id: UUID, name: str, exclude: UUID | None = None) -> str:
    base = _slugify(name)
    candidate = base
    suffix = 2
    while True:
        q = select(ExpenseCategory.id).where(
            ExpenseCategory.space_id == space_id, ExpenseCategory.slug == candidate
        )
        if exclude is not None:
            q = q.where(ExpenseCategory.id != exclude)
        if db.scalar(q) is None:
            return candidate
        candidate = f"{base[:76]}-{suffix}"
        suffix += 1


# --- categories ---------------------------------------------------------


def categories(space_id: UUID, db: Session, user: User, include_archived: bool):
    _space(space_id, db, user)
    q = select(ExpenseCategory).where(ExpenseCategory.space_id == space_id)
    if not include_archived:
        q = q.where(ExpenseCategory.archived_at.is_(None))
    return db.scalars(q.order_by(ExpenseCategory.sort_order, ExpenseCategory.name)).all()


def create_category(space_id: UUID, data: CategoryIn, db: Session, user: User):
    _space(space_id, db, user)
    values = data.model_dump()
    row = ExpenseCategory(
        id=uuid4(),
        space_id=space_id,
        slug=_unique_slug(db, space_id, values["name"]),
        **values,
    )
    db.add(row)
    _commit(db)
    db.refresh(row)
    return row


def update_category(space_id: UUID, item_id: UUID, data: CategoryPatch, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(
        select(ExpenseCategory).where(
            ExpenseCategory.id == item_id, ExpenseCategory.space_id == space_id
        )
    )
    if row is None:
        raise HTTPException(404, "Expense category not found")
    values = data.model_dump(exclude_unset=True)
    if "name" in values and values["name"] != row.name:
        row.slug = _unique_slug(db, space_id, values["name"], exclude=row.id)
    for key, value in values.items():
        setattr(row, key, value)
    _commit(db)
    return row


def archive_category(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(
        select(ExpenseCategory).where(
            ExpenseCategory.id == item_id, ExpenseCategory.space_id == space_id
        )
    )
    if row is None:
        raise HTTPException(404, "Expense category not found")
    row.archived_at = datetime.now(UTC)
    _commit(db)


# --- expenses -----------------------------------------------------------


def expenses(
    space_id: UUID,
    db: Session,
    user: User,
    date_from: date | None,
    date_to: date | None,
    category_id: UUID | None,
    search: str | None,
    limit: int,
    offset: int,
):
    _space(space_id, db, user)
    q = select(Expense).where(Expense.space_id == space_id)
    if date_from:
        q = q.where(Expense.spent_on >= date_from)
    if date_to:
        q = q.where(Expense.spent_on <= date_to)
    if category_id:
        q = q.where(Expense.category_id == category_id)
    if search:
        pattern = f"%{search.strip()}%"
        q = q.where(Expense.description.ilike(pattern) | Expense.merchant.ilike(pattern))
    q = q.order_by(Expense.spent_on.desc(), Expense.created_at.desc())
    return db.scalars(q.limit(limit).offset(offset)).all()


def get_expense(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(select(Expense).where(Expense.id == item_id, Expense.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Expense not found")
    return row


def create_expense(space_id: UUID, data: ExpenseIn, db: Session, user: User):
    _space(space_id, db, user)
    _check_category(db, space_id, data.category_id)
    check_account(db, space_id, data.account_id)
    _check_payment_method(data.payment_method)
    values = data.model_dump()
    values["currency"] = values["currency"].upper()
    row = Expense(id=uuid4(), space_id=space_id, **values)
    db.add(row)
    _commit(db)
    db.refresh(row)
    return row


def update_expense(space_id: UUID, item_id: UUID, data: ExpensePatch, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(select(Expense).where(Expense.id == item_id, Expense.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Expense not found")
    values = data.model_dump(exclude_unset=True)
    _check_category(db, space_id, values.get("category_id"))
    check_account(db, space_id, values.get("account_id"))
    _check_payment_method(values.get("payment_method"))
    if values.get("currency"):
        values["currency"] = values["currency"].upper()
    for key, value in values.items():
        setattr(row, key, value)
    _commit(db)
    return row


def delete_expense(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(select(Expense).where(Expense.id == item_id, Expense.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Expense not found")
    db.delete(row)
    _commit(db)


# --- summary ------------------------------------------------------------


def _total_between(db: Session, space_id: UUID, start: date, end: date) -> float:
    return _money(
        db.scalar(
            select(func.coalesce(func.sum(Expense.amount), 0)).where(
                Expense.space_id == space_id,
                Expense.spent_on >= start,
                Expense.spent_on <= end,
            )
        )
    )


def summary(space_id: UUID, db: Session, user: User, date_from: date | None, date_to: date | None):
    _space(space_id, db, user)
    today = datetime.now(UTC).date()
    end = date_to or today
    start = date_from or end.replace(day=1)
    if start > end:
        raise HTTPException(422, "The start date must fall on or before the end date")

    span = (end - start).days + 1
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=span - 1)

    rows = db.execute(
        select(
            Expense.category_id,
            func.coalesce(func.sum(Expense.amount), 0),
            func.count(Expense.id),
        )
        .where(Expense.space_id == space_id, Expense.spent_on >= start, Expense.spent_on <= end)
        .group_by(Expense.category_id)
    ).all()

    lookup = {
        row.id: row
        for row in db.scalars(
            select(ExpenseCategory).where(ExpenseCategory.space_id == space_id)
        ).all()
    }
    total = _money(sum(row[1] for row in rows))

    by_category = sorted(
        (
            {
                "category_id": str(category_id) if category_id else None,
                "name": lookup[category_id].name if category_id in lookup else "Uncategorised",
                "color": lookup[category_id].color if category_id in lookup else None,
                "icon": lookup[category_id].icon if category_id in lookup else None,
                "total": _money(amount),
                "count": count,
                "share": round(_money(amount) / total * 100, 1) if total else 0.0,
                "monthly_budget": (
                    _money(lookup[category_id].monthly_budget)
                    if category_id in lookup and lookup[category_id].monthly_budget is not None
                    else None
                ),
            }
            for category_id, amount, count in rows
        ),
        key=lambda item: item["total"],
        reverse=True,
    )

    daily = dict(
        db.execute(
            select(Expense.spent_on, func.coalesce(func.sum(Expense.amount), 0))
            .where(Expense.space_id == space_id, Expense.spent_on >= start, Expense.spent_on <= end)
            .group_by(Expense.spent_on)
        ).all()
    )
    by_day = [
        {
            "date": (start + timedelta(days=offset)).isoformat(),
            "total": _money(daily.get(start + timedelta(days=offset))),
        }
        for offset in range(span)
    ]

    by_method = [
        {"method": method, "total": _money(amount)}
        for method, amount in db.execute(
            select(Expense.payment_method, func.coalesce(func.sum(Expense.amount), 0))
            .where(Expense.space_id == space_id, Expense.spent_on >= start, Expense.spent_on <= end)
            .group_by(Expense.payment_method)
            .order_by(func.coalesce(func.sum(Expense.amount), 0).desc())
        ).all()
    ]

    count = sum(row[2] for row in rows)
    previous_total = _total_between(db, space_id, previous_start, previous_end)
    budgeted = _money(
        sum(
            category.monthly_budget
            for category in lookup.values()
            if category.monthly_budget is not None and category.archived_at is None
        )
    )

    return {
        "from": start.isoformat(),
        "to": end.isoformat(),
        "days": span,
        "total": total,
        "count": count,
        "daily_average": round(total / span, 2) if span else 0.0,
        "largest": max((item["total"] for item in by_category), default=0.0),
        "previous_total": previous_total,
        "change_pct": (
            round((total - previous_total) / previous_total * 100, 1) if previous_total else None
        ),
        "budget_total": budgeted,
        "budget_used_pct": round(total / budgeted * 100, 1) if budgeted else None,
        "by_category": by_category,
        "by_day": by_day,
        "by_payment_method": by_method,
    }
