from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.notifications import service

router = APIRouter(tags=["Notifications"])


@router.get("/spaces/{space_id}/notifications")
def notifications(space_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return service.notifications(space_id, db, user)


@router.post("/spaces/{space_id}/notifications/read", status_code=204)
def mark_read(space_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return service.mark_read(space_id, db, user)


@router.post("/spaces/{space_id}/notifications/{notification_id}/confirm-all")
def confirm_all(
    space_id: UUID, notification_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.confirm_all(space_id, notification_id, db, user)


@router.post("/spaces/{space_id}/notification-actions/{action_id}/confirm")
def confirm_action(
    space_id: UUID, action_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.confirm_action(space_id, action_id, db, user)


@router.post("/spaces/{space_id}/notification-actions/{action_id}/dismiss")
def dismiss_action(
    space_id: UUID, action_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.dismiss_action(space_id, action_id, db, user)
