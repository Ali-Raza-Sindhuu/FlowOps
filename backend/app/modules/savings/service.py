from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.common.resources import _commit, _space
from app.models import AccountTransfer, SavingsContribution, SavingsGoal, User
from app.modules.accounts.service import check_account
from app.modules.savings.models import SAVINGS_KINDS, SAVINGS_STATUSES
from app.modules.savings.schemas import (
    AllocationIn,
    ContributionIn,
    GoalOrderIn,
    SavingsGoalIn,
    SavingsGoalPatch,
)


def _money(value: Decimal | float | int | None) -> float:
    return round(float(value or 0), 2)


def _check_status(status: str | None) -> None:
    if status is not None and status not in SAVINGS_STATUSES:
        raise HTTPException(422, "Invalid savings goal status")


def _check_kind(kind: str | None) -> None:
    if kind is not None and kind not in SAVINGS_KINDS:
        raise HTTPException(422, "Invalid savings goal type")


def _today() -> date:
    return datetime.now(UTC).date()


def _month_totals(db: Session, goal_ids: list[UUID], day: date) -> dict[UUID, float]:
    """What each goal received in the calendar month of `day`: what counts for monthly goals."""
    if not goal_ids:
        return {}
    start = day.replace(day=1)
    end = (start + timedelta(days=32)).replace(day=1)
    rows = db.execute(
        select(SavingsContribution.goal_id, func.coalesce(func.sum(SavingsContribution.amount), 0))
        .where(
            SavingsContribution.goal_id.in_(goal_ids),
            SavingsContribution.happened_on >= start,
            SavingsContribution.happened_on < end,
        )
        .group_by(SavingsContribution.goal_id)
    ).all()
    return {goal_id: _money(total) for goal_id, total in rows}


def _owned_goal(space_id: UUID, item_id: UUID, db: Session) -> SavingsGoal:
    row = db.scalar(
        select(SavingsGoal).where(SavingsGoal.id == item_id, SavingsGoal.space_id == space_id)
    )
    if row is None:
        raise HTTPException(404, "Savings goal not found")
    return row


def _saved_totals(db: Session, goal_ids: list[UUID]) -> dict[UUID, tuple[float, int]]:
    if not goal_ids:
        return {}
    rows = db.execute(
        select(
            SavingsContribution.goal_id,
            func.coalesce(func.sum(SavingsContribution.amount), 0),
            func.count(SavingsContribution.id),
        )
        .where(SavingsContribution.goal_id.in_(goal_ids))
        .group_by(SavingsContribution.goal_id)
    ).all()
    return {goal_id: (_money(total), count) for goal_id, total, count in rows}


def _present(goal: SavingsGoal, saved: float, contributions: int, this_month: float = 0.0) -> dict:
    target = _money(goal.target_amount)
    today = _today()
    monthly = goal.kind == "monthly"
    if monthly:
        # A monthly goal starts again every month: progress is this month's amount against the need.
        next_month = (today.replace(day=1) + timedelta(days=32)).replace(day=1)
        remaining = round(max(target - this_month, 0), 2)
        progress = round(min(this_month / target * 100, 100), 1) if target else 0.0
        days_left = (next_month - today).days - 1
        per_week = None
    else:
        remaining = round(max(target - saved, 0), 2)
        progress = round(min(saved / target * 100, 100), 1) if target else 0.0
        days_left = (goal.target_date - today).days if goal.target_date else None
        per_week = (
            round(remaining / max(days_left / 7, 1), 2)
            if days_left is not None and days_left > 0 and remaining > 0
            else None
        )
    return {
        "id": str(goal.id),
        "title": goal.title,
        "kind": goal.kind,
        "note": goal.note,
        "target_amount": target,
        "saved_amount": saved,
        "saved_this_month": this_month,
        "remaining_amount": remaining,
        "progress": progress,
        "currency": goal.currency,
        "target_date": goal.target_date.isoformat() if goal.target_date and not monthly else None,
        "status": goal.status,
        "icon": goal.icon,
        "color": goal.color,
        "sort_order": goal.sort_order,
        "contributions": contributions,
        "days_left": days_left,
        "per_week_needed": per_week,
        "archived_at": goal.archived_at.isoformat() if goal.archived_at else None,
        "created_at": goal.created_at.isoformat() if goal.created_at else None,
    }


def _present_all(db: Session, rows: list[SavingsGoal]) -> list[dict]:
    ids = [row.id for row in rows]
    totals, month = _saved_totals(db, ids), _month_totals(db, ids, _today())
    return [_present(row, *totals.get(row.id, (0.0, 0)), month.get(row.id, 0.0)) for row in rows]


def _present_one(db: Session, row: SavingsGoal) -> dict:
    return _present_all(db, [row])[0]


def goals(space_id: UUID, db: Session, user: User, include_archived: bool):
    _space(space_id, db, user)
    q = select(SavingsGoal).where(SavingsGoal.space_id == space_id)
    if not include_archived:
        q = q.where(SavingsGoal.archived_at.is_(None))
    return _present_all(db, list(db.scalars(q.order_by(*_PRIORITY)).all()))


# Priority order: the order the person set, then the nearest target date, then the oldest goal.
_PRIORITY = (
    SavingsGoal.sort_order,
    SavingsGoal.target_date.asc().nulls_last(),
    SavingsGoal.created_at,
)


def reorder_goals(space_id: UUID, data: GoalOrderIn, db: Session, user: User):
    """Set goal priority: the first id is filled first when money goes into savings."""
    _space(space_id, db, user)
    rows = {
        row.id: row
        for row in db.scalars(select(SavingsGoal).where(SavingsGoal.space_id == space_id)).all()
    }
    if len(set(data.ids)) != len(data.ids) or any(goal_id not in rows for goal_id in data.ids):
        raise HTTPException(422, "Give each of your goals once")
    for position, goal_id in enumerate(data.ids, start=1):
        rows[goal_id].sort_order = position
    _commit(db)
    return goals(space_id, db, user, False)


def allocate(space_id: UUID, data: AllocationIn, db: Session, user: User):
    """
    Put money into savings: fill active goals one at a time in priority order, each up to what
    it still needs. Anything beyond every goal stays in the savings wallet, not tied to a goal.
    """
    _space(space_id, db, user)
    if data.from_account_id and not data.to_account_id:
        raise HTTPException(422, "Choose the savings wallet the money goes to")
    if data.from_account_id and data.from_account_id == data.to_account_id:
        raise HTTPException(422, "The money is already in that wallet")
    check_account(db, space_id, data.from_account_id)
    check_account(db, space_id, data.to_account_id)

    active = db.scalars(
        select(SavingsGoal)
        .where(
            SavingsGoal.space_id == space_id,
            SavingsGoal.archived_at.is_(None),
            SavingsGoal.status == "active",
        )
        .order_by(*_PRIORITY)
    ).all()
    ids = [goal.id for goal in active]
    totals, month = _saved_totals(db, ids), _month_totals(db, ids, data.happened_on)
    # Monthly musts come before everything else, then one-off goals, each in priority order.
    active = sorted(active, key=lambda goal: goal.kind != "monthly")

    def have(goal: SavingsGoal) -> Decimal:
        value = month.get(goal.id, 0.0) if goal.kind == "monthly" else totals.get(goal.id, (0.0, 0))[0]
        return Decimal(str(value))

    left = Decimal(data.amount)
    split: list[tuple[SavingsGoal, Decimal]] = []
    for goal in active:
        if left <= 0:
            break
        needed = Decimal(str(goal.target_amount)) - have(goal)
        share = min(left, needed)
        if share > 0:
            split.append((goal, share))
            left -= share

    result = {
        "amount": _money(data.amount),
        "allocations": [
            {"goal_id": str(goal.id), "title": goal.title, "kind": goal.kind, "amount": _money(share)}
            for goal, share in split
        ],
        "unassigned": _money(left),
        "transfer_id": None,
    }
    if data.preview:
        return result

    transfer = None
    if data.from_account_id:
        transfer = AccountTransfer(
            id=uuid4(), space_id=space_id, from_account_id=data.from_account_id,
            to_account_id=data.to_account_id, amount=data.amount, happened_on=data.happened_on,
            note=data.note or "Moved to savings",
        )
        db.add(transfer)
        db.flush()
    for goal, share in split:
        db.add(SavingsContribution(
            id=uuid4(), goal_id=goal.id, amount=share, happened_on=data.happened_on,
            note=data.note, transfer_id=transfer.id if transfer else None,
        ))
        if goal.kind == "goal" and have(goal) + share >= goal.target_amount:
            goal.status = "achieved"
    _commit(db)
    result["transfer_id"] = str(transfer.id) if transfer else None
    return result


def get_goal(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    return _present_one(db, _owned_goal(space_id, item_id, db))


def create_goal(space_id: UUID, data: SavingsGoalIn, db: Session, user: User):
    _space(space_id, db, user)
    _check_status(data.status)
    _check_kind(data.kind)
    values = data.model_dump()
    values["currency"] = values["currency"].upper()
    row = SavingsGoal(id=uuid4(), space_id=space_id, **values)
    db.add(row)
    _commit(db)
    db.refresh(row)
    return _present(row, 0.0, 0)


def update_goal(space_id: UUID, item_id: UUID, data: SavingsGoalPatch, db: Session, user: User):
    _space(space_id, db, user)
    row = _owned_goal(space_id, item_id, db)
    values = data.model_dump(exclude_unset=True)
    _check_status(values.get("status"))
    _check_kind(values.get("kind"))
    if values.get("kind") == "monthly" and row.status == "achieved":
        row.status = "active"
    if values.get("currency"):
        values["currency"] = values["currency"].upper()
    for key, value in values.items():
        setattr(row, key, value)
    _commit(db)
    db.refresh(row)
    return _present_one(db, row)


def archive_goal(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = _owned_goal(space_id, item_id, db)
    row.archived_at = datetime.now(UTC)
    _commit(db)


def contributions(space_id: UUID, item_id: UUID, db: Session, user: User, limit: int):
    _space(space_id, db, user)
    _owned_goal(space_id, item_id, db)
    rows = db.scalars(
        select(SavingsContribution)
        .where(SavingsContribution.goal_id == item_id)
        .order_by(SavingsContribution.happened_on.desc(), SavingsContribution.created_at.desc())
        .limit(limit)
    ).all()
    return [
        {
            "id": str(row.id),
            "goal_id": str(row.goal_id),
            "amount": _money(row.amount),
            "happened_on": row.happened_on.isoformat(),
            "note": row.note,
        }
        for row in rows
    ]


def add_contribution(space_id: UUID, item_id: UUID, data: ContributionIn, db: Session, user: User):
    _space(space_id, db, user)
    goal = _owned_goal(space_id, item_id, db)
    if data.amount == 0:
        raise HTTPException(422, "A contribution needs a non-zero amount")
    row = SavingsContribution(id=uuid4(), goal_id=item_id, **data.model_dump())
    db.add(row)
    _commit(db)
    db.refresh(row)
    saved, count = _saved_totals(db, [goal.id]).get(goal.id, (0.0, 0))
    if goal.kind == "goal" and goal.status == "active" and saved >= _money(goal.target_amount):
        goal.status = "achieved"
        _commit(db)
    return {
        "id": str(row.id),
        "goal_id": str(row.goal_id),
        "amount": _money(row.amount),
        "happened_on": row.happened_on.isoformat(),
        "note": row.note,
        "goal": _present_one(db, goal),
    }


def reopen_short_goals(db: Session, space_id: UUID) -> None:
    """A goal marked achieved goes back to saving once money taken out leaves it short."""
    achieved = db.scalars(
        select(SavingsGoal).where(
            SavingsGoal.space_id == space_id,
            SavingsGoal.status == "achieved",
            SavingsGoal.kind == "goal",
        )
    ).all()
    totals = _saved_totals(db, [goal.id for goal in achieved])
    for goal in achieved:
        if totals.get(goal.id, (0.0, 0))[0] < _money(goal.target_amount):
            goal.status = "active"
    _commit(db)


def delete_contribution(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(
        select(SavingsContribution)
        .join(SavingsGoal, SavingsGoal.id == SavingsContribution.goal_id)
        .where(SavingsContribution.id == item_id, SavingsGoal.space_id == space_id)
    )
    if row is None:
        raise HTTPException(404, "Contribution not found")
    db.delete(row)
    _commit(db)
    reopen_short_goals(db, space_id)


def summary(space_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    rows = list(db.scalars(
        select(SavingsGoal)
        .where(SavingsGoal.space_id == space_id, SavingsGoal.archived_at.is_(None))
        .order_by(*_PRIORITY)
    ).all())
    presented = _present_all(db, rows)
    goals_only = [item for item in presented if item["kind"] == "goal"]
    monthly = [item for item in presented if item["kind"] == "monthly" and item["status"] == "active"]
    active = [item for item in goals_only if item["status"] == "active"]
    saved_total = round(sum(item["saved_amount"] for item in presented), 2)
    goal_saved = round(sum(item["saved_amount"] for item in goals_only), 2)
    target_total = round(sum(item["target_amount"] for item in goals_only), 2)
    today = _today()
    month_start = today.replace(day=1)
    saved_this_month = _money(
        db.scalar(
            select(func.coalesce(func.sum(SavingsContribution.amount), 0))
            .join(SavingsGoal, SavingsGoal.id == SavingsContribution.goal_id)
            .where(
                SavingsGoal.space_id == space_id,
                SavingsContribution.happened_on >= month_start,
                SavingsContribution.happened_on <= today,
            )
        )
    )
    return {
        "goals": len(goals_only),
        "active_goals": len(active),
        "achieved_goals": len([item for item in goals_only if item["status"] == "achieved"]),
        "saved_total": saved_total,
        "target_total": target_total,
        "remaining_total": round(max(target_total - goal_saved, 0), 2),
        "progress": round(min(goal_saved / target_total * 100, 100), 1) if target_total else 0.0,
        "saved_this_month": saved_this_month,
        # Monthly musts: what they need every month, and what is still due this month.
        "monthly_required": round(sum(item["target_amount"] for item in monthly), 2),
        "monthly_saved": round(sum(min(item["saved_this_month"], item["target_amount"]) for item in monthly), 2),
        "monthly_due": round(sum(item["remaining_amount"] for item in monthly), 2),
        "next_up": sorted(
            [item for item in active if item["target_date"]],
            key=lambda item: item["target_date"],
        )[:3],
    }
