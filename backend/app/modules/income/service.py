from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.common.resources import _commit, _space
from app.models import Income, User
from app.modules.accounts.service import check_account
from app.modules.income.models import FREQUENCIES
from app.modules.income.schemas import IncomeIn, IncomePatch


def _money(value: Decimal | float | int | None) -> float:
    return round(float(value or 0), 2)


def _check_frequency(frequency: str | None) -> None:
    if frequency is not None and frequency not in FREQUENCIES:
        raise HTTPException(422, "Invalid frequency")


def incomes(
    space_id: UUID,
    db: Session,
    user: User,
    date_from: date | None,
    date_to: date | None,
    limit: int,
    offset: int,
):
    _space(space_id, db, user)
    q = select(Income).where(Income.space_id == space_id)
    if date_from:
        q = q.where(Income.received_on >= date_from)
    if date_to:
        q = q.where(Income.received_on <= date_to)
    return db.scalars(
        q.order_by(Income.received_on.desc(), Income.created_at.desc()).limit(limit).offset(offset)
    ).all()


def create_income(space_id: UUID, data: IncomeIn, db: Session, user: User):
    _space(space_id, db, user)
    _check_frequency(data.frequency)
    check_account(db, space_id, data.account_id)
    values = data.model_dump()
    values["currency"] = values["currency"].upper()
    row = Income(id=uuid4(), space_id=space_id, **values)
    db.add(row)
    _commit(db)
    db.refresh(row)
    return row


def update_income(space_id: UUID, item_id: UUID, data: IncomePatch, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(select(Income).where(Income.id == item_id, Income.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Income entry not found")
    values = data.model_dump(exclude_unset=True)
    _check_frequency(values.get("frequency"))
    check_account(db, space_id, values.get("account_id"))
    if values.get("currency"):
        values["currency"] = values["currency"].upper()
    for key, value in values.items():
        setattr(row, key, value)
    _commit(db)
    return row


def delete_income(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(select(Income).where(Income.id == item_id, Income.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Income entry not found")
    db.delete(row)
    _commit(db)


def summary(space_id: UUID, db: Session, user: User, date_from: date | None, date_to: date | None):
    _space(space_id, db, user)
    today = datetime.now(UTC).date()
    end = date_to or today
    start = date_from or end.replace(day=1)
    if start > end:
        raise HTTPException(422, "The start date must fall on or before the end date")
    span = (end - start).days + 1

    total = _money(
        db.scalar(
            select(func.coalesce(func.sum(Income.amount), 0)).where(
                Income.space_id == space_id, Income.received_on >= start, Income.received_on <= end
            )
        )
    )
    count = db.scalar(
        select(func.count(Income.id)).where(
            Income.space_id == space_id, Income.received_on >= start, Income.received_on <= end
        )
    )
    by_source = [
        {"source": source, "total": _money(amount), "count": entries}
        for source, amount, entries in db.execute(
            select(
                Income.source,
                func.coalesce(func.sum(Income.amount), 0),
                func.count(Income.id),
            )
            .where(
                Income.space_id == space_id, Income.received_on >= start, Income.received_on <= end
            )
            .group_by(Income.source)
            .order_by(func.coalesce(func.sum(Income.amount), 0).desc())
        ).all()
    ]
    daily = dict(
        db.execute(
            select(Income.received_on, func.coalesce(func.sum(Income.amount), 0))
            .where(
                Income.space_id == space_id, Income.received_on >= start, Income.received_on <= end
            )
            .group_by(Income.received_on)
        ).all()
    )
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=span - 1)
    previous_total = _money(
        db.scalar(
            select(func.coalesce(func.sum(Income.amount), 0)).where(
                Income.space_id == space_id,
                Income.received_on >= previous_start,
                Income.received_on <= previous_end,
            )
        )
    )
    return {
        "from": start.isoformat(),
        "to": end.isoformat(),
        "days": span,
        "total": total,
        "count": count or 0,
        "daily_average": round(total / span, 2) if span else 0.0,
        "previous_total": previous_total,
        "change_pct": (
            round((total - previous_total) / previous_total * 100, 1) if previous_total else None
        ),
        "by_source": by_source,
        "by_day": [
            {
                "date": (start + timedelta(days=offset)).isoformat(),
                "total": _money(daily.get(start + timedelta(days=offset))),
            }
            for offset in range(span)
        ],
    }
