from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.auth import service
from app.modules.auth.schemas import Refresh
from app.modules.users.schemas import UserView

router = APIRouter(tags=["Authentication"])


@router.post("/auth/personal-session")
def personal_session(db: Session = Depends(get_db)) -> dict:
    """Open the owner's session; this space has no sign-in screen."""
    return service.personal_session(db)


@router.post("/auth/refresh")
def refresh(data: Refresh, db: Session = Depends(get_db)) -> dict:
    return service.rotate_refresh_token(db, data.refresh_token)


@router.get("/auth/me", response_model=UserView)
def me(user: User = Depends(current_user)) -> User:
    return user
