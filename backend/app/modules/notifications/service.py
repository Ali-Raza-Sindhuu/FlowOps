from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.common.resources import _commit, _space
from app.models import Account, Notification, NotificationAction, User
from app.modules.accounts.service import accounts as account_list
from app.modules.savings.schemas import AllocationIn
from app.modules.savings.service import allocate


def _money(value: Decimal | float | int | None) -> float:
    return round(float(value or 0), 2)


def local_today(user: User) -> date:
    """The person's own date: a new day starts at their midnight, not the server's."""
    try:
        zone = ZoneInfo(user.timezone or "UTC")
    except ZoneInfoNotFoundError:
        zone = ZoneInfo("UTC")
    return datetime.now(UTC).astimezone(zone).date()


def sweep_target(db: Session, space_id: UUID, user: User) -> Account | None:
    """Where the nightly move goes: the chosen savings wallet, else the first one."""
    wallets = db.scalars(
        select(Account)
        .where(Account.space_id == space_id, Account.is_savings.is_(True), Account.archived_at.is_(None))
        .order_by(Account.sort_order, Account.created_at)
    ).all()
    chosen = str((user.preferences or {}).get("sweep_account_id") or "")
    return next((wallet for wallet in wallets if str(wallet.id) == chosen), wallets[0] if wallets else None)


def ensure_sweep(space_id: UUID, db: Session, user: User) -> None:
    """
    After midnight, suggest moving what every everyday account holds into the savings wallet.
    Nothing moves until each step is confirmed. Yesterday's unconfirmed steps are retired, since
    today's suggestion uses the balances as they are now.
    """
    if (user.preferences or {}).get("nightly_sweep") is False:
        return
    target = sweep_target(db, space_id, user)
    if target is None:
        return
    today = local_today(user)
    existing = db.scalar(
        select(Notification).where(
            Notification.space_id == space_id, Notification.kind == "sweep", Notification.day == today
        )
    )
    if existing is not None:
        _retarget(db, space_id, user, existing, target)
        return
    sources = _sources(space_id, db, user, target)
    if not sources:
        return
    db.execute(
        update(NotificationAction)
        .where(
            NotificationAction.status == "pending",
            NotificationAction.notification_id.in_(
                select(Notification.id).where(Notification.space_id == space_id, Notification.kind == "sweep")
            ),
        )
        .values(status="expired")
    )
    notice = Notification(
        id=uuid4(), space_id=space_id, kind="sweep", day=today,
        title=f"Move what your accounts hold to {target.name}",
        body="Confirm each move, and it goes into your savings goals in priority order.",
    )
    db.add(notice)
    for item in sources:
        db.add(NotificationAction(
            id=uuid4(), notification_id=notice.id, from_account_id=item["id"],
            to_account_id=target.id, amount=Decimal(str(item["balance"])),
        ))
    try:
        db.commit()
    except IntegrityError:
        # Another request made today's notification at the same moment.
        db.rollback()


def _sources(space_id: UUID, db: Session, user: User, target: Account) -> list[dict]:
    """Everyday accounts that hold money: each is suggested as one move into the savings wallet."""
    return [
        item for item in account_list(space_id, db, user)
        if not item["is_savings"] and item["id"] != target.id and item["balance"] > 0
    ]


def _retarget(db: Session, space_id: UUID, user: User, notice: Notification, target: Account) -> None:
    """If the savings wallet changed during the day, today's waiting moves go to the new one."""
    waiting = db.scalars(
        select(NotificationAction).where(
            NotificationAction.notification_id == notice.id, NotificationAction.status == "pending"
        )
    ).all()
    if not waiting or all(action.to_account_id == target.id for action in waiting):
        return
    for action in waiting:
        action.status = "expired"
    for item in _sources(space_id, db, user, target):
        db.add(NotificationAction(
            id=uuid4(), notification_id=notice.id, from_account_id=item["id"],
            to_account_id=target.id, amount=Decimal(str(item["balance"])),
        ))
    notice.title = f"Move what your accounts hold to {target.name}"
    notice.read_at = None
    _commit(db)


def _present(db: Session, space_id: UUID, rows: list[Notification]) -> list[dict]:
    names = dict(db.execute(select(Account.id, Account.name).where(Account.space_id == space_id)).all())
    actions = db.scalars(
        select(NotificationAction)
        .where(NotificationAction.notification_id.in_([row.id for row in rows]))
        .order_by(NotificationAction.amount.desc())
    ).all() if rows else []
    by_notice: dict[UUID, list[dict]] = {}
    for action in actions:
        by_notice.setdefault(action.notification_id, []).append({
            "id": str(action.id),
            "from_account_id": str(action.from_account_id),
            "from_name": names.get(action.from_account_id, "Archived account"),
            "to_account_id": str(action.to_account_id),
            "to_name": names.get(action.to_account_id, "Archived account"),
            "amount": _money(action.amount),
            "status": action.status,
            "transfer_id": str(action.transfer_id) if action.transfer_id else None,
        })
    return [{
        "id": str(row.id),
        "kind": row.kind,
        "day": row.day.isoformat(),
        "title": row.title,
        "body": row.body,
        "read": row.read_at is not None,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "actions": by_notice.get(row.id, []),
    } for row in rows]


def notifications(space_id: UUID, db: Session, user: User, limit: int = 30):
    _space(space_id, db, user)
    ensure_sweep(space_id, db, user)
    rows = list(db.scalars(
        select(Notification)
        .where(Notification.space_id == space_id)
        .order_by(Notification.day.desc(), Notification.created_at.desc())
        .limit(limit)
    ).all())
    items = _present(db, space_id, rows)
    pending = sum(1 for item in items for action in item["actions"] if action["status"] == "pending")
    return {"items": items, "pending": pending, "unread": sum(1 for item in items if not item["read"])}


def mark_read(space_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    db.execute(
        update(Notification)
        .where(Notification.space_id == space_id, Notification.read_at.is_(None))
        .values(read_at=datetime.now(UTC))
    )
    _commit(db)


def _action(db: Session, space_id: UUID, action_id: UUID) -> NotificationAction:
    row = db.scalar(
        select(NotificationAction)
        .join(Notification, Notification.id == NotificationAction.notification_id)
        .where(NotificationAction.id == action_id, Notification.space_id == space_id)
    )
    if row is None:
        raise HTTPException(404, "Notification step not found")
    return row


def confirm_action(space_id: UUID, action_id: UUID, db: Session, user: User):
    """Make the move: never more than the account holds now, split across goals like any saving."""
    _space(space_id, db, user)
    row = _action(db, space_id, action_id)
    if row.status != "pending":
        raise HTTPException(409, "This step was already handled")
    balance = next(
        (item["balance"] for item in account_list(space_id, db, user) if item["id"] == row.from_account_id),
        0.0,
    )
    amount = min(Decimal(str(balance)), row.amount)
    if amount <= 0:
        row.status = "expired"
        _commit(db)
        raise HTTPException(409, "That account has nothing left to move")
    result = allocate(space_id, AllocationIn(
        amount=amount, happened_on=local_today(user), from_account_id=row.from_account_id,
        to_account_id=row.to_account_id, note="Nightly move to savings",
    ), db, user)
    row = _action(db, space_id, action_id)
    row.status = "done"
    row.transfer_id = UUID(result["transfer_id"]) if result["transfer_id"] else None
    _commit(db)
    return {"id": str(row.id), "status": row.status, "amount": _money(amount), "allocation": result}


def dismiss_action(space_id: UUID, action_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = _action(db, space_id, action_id)
    if row.status == "pending":
        row.status = "dismissed"
        _commit(db)
    return {"id": str(row.id), "status": row.status}


def confirm_all(space_id: UUID, notification_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    ids = db.scalars(
        select(NotificationAction.id)
        .join(Notification, Notification.id == NotificationAction.notification_id)
        .where(
            Notification.id == notification_id,
            Notification.space_id == space_id,
            NotificationAction.status == "pending",
        )
    ).all()
    done, skipped = [], []
    for action_id in ids:
        try:
            done.append(confirm_action(space_id, action_id, db, user))
        except HTTPException:
            skipped.append(str(action_id))
    return {"done": done, "skipped": skipped}
