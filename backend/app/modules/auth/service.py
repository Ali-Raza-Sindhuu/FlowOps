from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    token_hash,
    verify_password,
)
from app.models import RefreshToken, User
from app.modules.auth.schemas import Login, Register
from app.modules.spaces.service import create_personal_space
from app.modules.users.schemas import UserView


def issue_tokens(user: User, db: Session) -> dict[str, str | int]:
    refresh = create_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=token_hash(refresh),
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_days),
        )
    )
    return {
        "access_token": create_access_token(user.id),
        "refresh_token": refresh,
        "token_type": "bearer",
        "expires_in": settings.access_token_minutes * 60,
    }


def register(db: Session, data: Register) -> dict:
    user = User(
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        display_name=data.display_name,
        timezone=data.timezone,
    )
    try:
        db.add(user)
        db.flush()
        space = create_personal_space(db, user)
        payload = issue_tokens(user, db)
        db.commit()
        payload["user"] = UserView.model_validate(user).model_dump(mode="json")
        payload["space_id"] = str(space.id)
        return payload
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists") from exc
    except Exception:
        db.rollback()
        raise


def login(db: Session, data: Login) -> dict:
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    try:
        payload = issue_tokens(user, db)
        db.commit()
        payload["user"] = UserView.model_validate(user).model_dump(mode="json")
        return payload
    except Exception:
        db.rollback()
        raise


def rotate_refresh_token(db: Session, token: str) -> dict:
    record = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash(token)).with_for_update()
    )
    now = datetime.now(UTC)
    if record is None or record.revoked_at is not None or record.expires_at <= now:
        raise HTTPException(401, "Invalid or expired refresh token")
    try:
        user = db.get(User, record.user_id)
        if user is None or not user.is_active:
            raise HTTPException(401, "Invalid refresh token")
        record.revoked_at = now
        payload = issue_tokens(user, db)
        db.commit()
        return payload
    except Exception:
        db.rollback()
        raise


def revoke_refresh_token(db: Session, user: User, token: str) -> None:
    record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash(token), RefreshToken.user_id == user.id
        )
    )
    if record is not None and record.revoked_at is None:
        record.revoked_at = datetime.now(UTC)
        db.commit()
