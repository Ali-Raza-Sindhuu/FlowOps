from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.common.resources import _commit, _space
from app.models import Account, AccountTransfer, Expense, Income, User
from app.modules.accounts.models import ACCOUNT_KINDS
from app.modules.accounts.schemas import AccountIn, AccountPatch, TransferIn


def _money(value: Decimal | float | int | None) -> float:
    return round(float(value or 0), 2)


def _check_kind(kind: str | None) -> None:
    if kind is not None and kind not in ACCOUNT_KINDS:
        raise HTTPException(422, "Invalid account type")


def check_account(db: Session, space_id: UUID, account_id: UUID | None) -> None:
    """Used by expenses and income: an entry may only point at an account in the same space."""
    if account_id is None:
        return
    found = db.scalar(
        select(Account.id).where(Account.id == account_id, Account.space_id == space_id)
    )
    if found is None:
        raise HTTPException(404, "Account not found")


def _get(db: Session, space_id: UUID, account_id: UUID) -> Account:
    row = db.scalar(select(Account).where(Account.id == account_id, Account.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Account not found")
    return row


def _sums(db: Session, space_id: UUID, column, account_col, date_col, since: date | None = None):
    q = select(account_col, func.coalesce(func.sum(column), 0)).where(
        account_col.is_not(None), *([date_col >= since] if since else [])
    )
    q = q.where(account_col.in_(select(Account.id).where(Account.space_id == space_id)))
    return {key: Decimal(value) for key, value in db.execute(q.group_by(account_col)).all()}


def _flows(db: Session, space_id: UUID, since: date | None = None) -> dict[str, dict]:
    """Money in and out of every account, optionally only from a date onwards."""
    return {
        "income": _sums(db, space_id, Income.amount, Income.account_id, Income.received_on, since),
        "expense": _sums(db, space_id, Expense.amount, Expense.account_id, Expense.spent_on, since),
        "in": _sums(
            db, space_id, AccountTransfer.amount, AccountTransfer.to_account_id,
            AccountTransfer.happened_on, since,
        ),
        "out": _sums(
            db, space_id, AccountTransfer.amount, AccountTransfer.from_account_id,
            AccountTransfer.happened_on, since,
        ),
    }


def _serialize(row: Account, all_time: dict, month: dict) -> dict:
    zero = Decimal(0)
    received = all_time["income"].get(row.id, zero) + all_time["in"].get(row.id, zero)
    spent = all_time["expense"].get(row.id, zero) + all_time["out"].get(row.id, zero)
    return {
        "id": row.id,
        "name": row.name,
        "kind": row.kind,
        "color": row.color,
        "opening_balance": _money(row.opening_balance),
        "opening_date": row.opening_date,
        "note": row.note,
        "sort_order": row.sort_order,
        "is_savings": row.is_savings,
        "archived_at": row.archived_at,
        "created_at": row.created_at,
        "balance": _money(row.opening_balance + received - spent),
        "total_in": _money(received),
        "total_out": _money(spent),
        "month_in": _money(month["income"].get(row.id, zero) + month["in"].get(row.id, zero)),
        "month_out": _money(month["expense"].get(row.id, zero) + month["out"].get(row.id, zero)),
    }


def _month_start() -> date:
    return datetime.now(UTC).date().replace(day=1)


def accounts(space_id: UUID, db: Session, user: User, include_archived: bool = False):
    _space(space_id, db, user)
    q = select(Account).where(Account.space_id == space_id)
    if not include_archived:
        q = q.where(Account.archived_at.is_(None))
    rows = db.scalars(q.order_by(Account.sort_order, Account.created_at)).all()
    all_time, month = _flows(db, space_id), _flows(db, space_id, _month_start())
    return [_serialize(row, all_time, month) for row in rows]


def summary(space_id: UUID, db: Session, user: User):
    items = accounts(space_id, db, user)
    # Across all accounts, moving money between them is neither income nor spending.
    month = _flows(db, space_id, _month_start())
    visible = {item["id"] for item in items}
    saved = sum(item["balance"] for item in items if item["is_savings"])
    everyday = {item["id"] for item in items if not item["is_savings"]}
    vaults = {item["id"] for item in items if item["is_savings"]}
    zero = Decimal(0)

    def total(flow: dict, ids: set) -> float:
        return _money(sum((flow.get(key, zero) for key in ids), zero))

    # Money moved between everyday accounts and savings wallets this month (net, into savings).
    moved = zero
    for row in db.scalars(
        select(AccountTransfer).where(
            AccountTransfer.space_id == space_id, AccountTransfer.happened_on >= _month_start()
        )
    ).all():
        if row.from_account_id in everyday and row.to_account_id in vaults:
            moved += row.amount
        elif row.from_account_id in vaults and row.to_account_id in everyday:
            moved -= row.amount
    spendable = sum(item["balance"] for item in items if not item["is_savings"])
    received, spent = total(month["income"], everyday), total(month["expense"], everyday)
    return {
        "total_balance": _money(sum(item["balance"] for item in items)),
        "savings_balance": _money(saved),
        "spendable_balance": _money(spendable),
        # This month in the everyday accounts: what they held before it, what came in, what was
        # spent from them and what was moved to savings. Together these give the spendable balance.
        "carried_over": _money(Decimal(str(spendable)) - Decimal(str(received)) + Decimal(str(spent)) + moved),
        "month_received": received,
        "month_spent": spent,
        "month_to_savings": _money(moved),
        "month_spent_from_savings": total(month["expense"], vaults),
        "opening_total": _money(sum(item["opening_balance"] for item in items)),
        "month_in": _money(sum(v for k, v in month["income"].items() if k in visible)),
        "month_out": _money(sum(v for k, v in month["expense"].items() if k in visible)),
        "count": len(items),
        "accounts": items,
    }


def create_account(space_id: UUID, data: AccountIn, db: Session, user: User):
    _space(space_id, db, user)
    _check_kind(data.kind)
    values = data.model_dump()
    values["name"] = values["name"].strip()
    if values.get("opening_date") is None:
        values["opening_date"] = datetime.now(UTC).date()
    row = Account(id=uuid4(), space_id=space_id, **values)
    db.add(row)
    _commit(db)
    db.refresh(row)
    return _one(db, space_id, row)


def _one(db: Session, space_id: UUID, row: Account) -> dict:
    return _serialize(row, _flows(db, space_id), _flows(db, space_id, _month_start()))


def update_account(space_id: UUID, item_id: UUID, data: AccountPatch, db: Session, user: User):
    _space(space_id, db, user)
    row = _get(db, space_id, item_id)
    values = data.model_dump(exclude_unset=True)
    _check_kind(values.get("kind"))
    if values.get("name"):
        values["name"] = values["name"].strip()
    for key, value in values.items():
        if key in ("opening_balance", "is_savings") and value is None:
            continue
        setattr(row, key, value)
    _commit(db)
    db.refresh(row)
    return _one(db, space_id, row)


def archive_account(space_id: UUID, item_id: UUID, db: Session, user: User):
    """Archive rather than delete: past expenses and income keep pointing at the account."""
    _space(space_id, db, user)
    row = _get(db, space_id, item_id)
    row.archived_at = datetime.now(UTC)
    _commit(db)


def activity(space_id: UUID, item_id: UUID, db: Session, user: User, limit: int = 100):
    """Every movement on one account, newest first, with the balance after each."""
    _space(space_id, db, user)
    account = _get(db, space_id, item_id)
    entries: list[dict] = []
    for row in db.scalars(select(Income).where(Income.account_id == item_id)).all():
        entries.append({
            "id": f"income:{row.id}", "kind": "income", "date": row.received_on,
            "title": row.source, "detail": row.note, "amount": _money(row.amount),
            "created_at": row.created_at,
        })
    for row in db.scalars(select(Expense).where(Expense.account_id == item_id)).all():
        entries.append({
            "id": f"expense:{row.id}", "kind": "expense", "date": row.spent_on,
            "title": row.description, "detail": row.merchant or row.note,
            "amount": -_money(row.amount), "created_at": row.created_at,
        })
    names = dict(db.execute(select(Account.id, Account.name).where(Account.space_id == space_id)).all())
    transfers = db.scalars(
        select(AccountTransfer).where(
            or_(AccountTransfer.from_account_id == item_id, AccountTransfer.to_account_id == item_id)
        )
    ).all()
    for row in transfers:
        incoming = row.to_account_id == item_id
        other = names.get(row.from_account_id if incoming else row.to_account_id, "another account")
        entries.append({
            "id": f"transfer:{row.id}", "kind": "transfer_in" if incoming else "transfer_out",
            "date": row.happened_on, "title": f"From {other}" if incoming else f"To {other}",
            "detail": row.note, "amount": _money(row.amount) * (1 if incoming else -1),
            "created_at": row.created_at,
        })
    entries.sort(key=lambda entry: (entry["date"], entry["created_at"]))
    running = _money(account.opening_balance)
    for entry in entries:
        running = round(running + entry["amount"], 2)
        entry["balance_after"] = running
    opening = {
        "id": f"opening:{account.id}", "kind": "opening", "date": account.opening_date,
        "title": "Starting balance", "detail": "Money already in this account",
        "amount": _money(account.opening_balance), "balance_after": _money(account.opening_balance),
    }
    for entry in entries:
        entry.pop("created_at", None)
    return {"entries": [*reversed(entries)][:limit] + [opening], "balance": running}


def transfers(space_id: UUID, db: Session, user: User, limit: int = 50):
    _space(space_id, db, user)
    return db.scalars(
        select(AccountTransfer)
        .where(AccountTransfer.space_id == space_id)
        .order_by(AccountTransfer.happened_on.desc(), AccountTransfer.created_at.desc())
        .limit(limit)
    ).all()


def create_transfer(space_id: UUID, data: TransferIn, db: Session, user: User):
    _space(space_id, db, user)
    if data.from_account_id == data.to_account_id:
        raise HTTPException(422, "Choose two different accounts")
    check_account(db, space_id, data.from_account_id)
    check_account(db, space_id, data.to_account_id)
    row = AccountTransfer(id=uuid4(), space_id=space_id, **data.model_dump())
    db.add(row)
    _commit(db)
    db.refresh(row)
    return row


def delete_transfer(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(
        select(AccountTransfer).where(
            AccountTransfer.id == item_id, AccountTransfer.space_id == space_id
        )
    )
    if row is None:
        raise HTTPException(404, "Transfer not found")
    db.delete(row)
    _commit(db)
    # Savings recorded with this transfer were removed with it (ON DELETE CASCADE).
    from app.modules.savings.service import reopen_short_goals

    reopen_short_goals(db, space_id)
