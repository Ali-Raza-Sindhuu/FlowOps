from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.accounts import service
from app.modules.accounts.schemas import AccountIn, AccountPatch, TransferIn

router = APIRouter(tags=["Accounts"])


@router.get("/spaces/{space_id}/accounts/summary")
def summary(space_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return service.summary(space_id, db, user)


@router.get("/spaces/{space_id}/accounts")
def accounts(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    include_archived: bool = False,
):
    return service.accounts(space_id, db, user, include_archived)


@router.post("/spaces/{space_id}/accounts", status_code=201)
def create_account(
    space_id: UUID, data: AccountIn, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.create_account(space_id, data, db, user)


@router.patch("/spaces/{space_id}/accounts/{item_id}")
def update_account(
    space_id: UUID,
    item_id: UUID,
    data: AccountPatch,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.update_account(space_id, item_id, data, db, user)


@router.delete("/spaces/{space_id}/accounts/{item_id}", status_code=204)
def archive_account(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.archive_account(space_id, item_id, db, user)


@router.get("/spaces/{space_id}/accounts/{item_id}/activity")
def activity(
    space_id: UUID,
    item_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    limit: int = Query(100, ge=1, le=500),
):
    return service.activity(space_id, item_id, db, user, limit)


@router.get("/spaces/{space_id}/transfers")
def transfers(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    limit: int = Query(50, ge=1, le=200),
):
    return service.transfers(space_id, db, user, limit)


@router.post("/spaces/{space_id}/transfers", status_code=201)
def create_transfer(
    space_id: UUID, data: TransferIn, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.create_transfer(space_id, data, db, user)


@router.delete("/spaces/{space_id}/transfers/{item_id}", status_code=204)
def delete_transfer(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.delete_transfer(space_id, item_id, db, user)
