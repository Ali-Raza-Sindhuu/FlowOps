from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.auth import service
from app.modules.auth.schemas import Login, Refresh, Register
from app.modules.users.schemas import UserView

router = APIRouter(tags=["Authentication"])


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(data: Register, db: Session = Depends(get_db)) -> dict:
    return service.register(db, data)


@router.post("/auth/login")
def login(data: Login, db: Session = Depends(get_db)) -> dict:
    return service.login(db, data)


@router.post("/auth/refresh")
def refresh(data: Refresh, db: Session = Depends(get_db)) -> dict:
    return service.rotate_refresh_token(db, data.refresh_token)


@router.post("/auth/logout", status_code=204)
def logout(
    data: Refresh, db: Session = Depends(get_db), user: User = Depends(current_user)
) -> Response:
    service.revoke_refresh_token(db, user, data.refresh_token)
    return Response(status_code=204)


@router.get("/auth/me", response_model=UserView)
def me(user: User = Depends(current_user)) -> User:
    return user
