from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.users.schemas import ProfileUpdate, UserView
from app.modules.users.service import update_profile

router = APIRouter(tags=["Users"])


@router.get("/users/me", response_model=UserView)
def get_profile(user: User = Depends(current_user)) -> User:
    return user


@router.patch("/users/me", response_model=UserView)
def patch_profile(
    data: ProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> User:
    return update_profile(db, user, data)
