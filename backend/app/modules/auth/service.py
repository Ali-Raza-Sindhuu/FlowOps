import secrets
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    token_hash,
)
from app.models import RefreshToken, User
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


def personal_session(db: Session) -> dict:
    """Open the single owner's session.

    This app runs as a private, single-person space, so there is no sign-in
    screen. The owner account and personal space are created on first use.
    """
    user = db.scalar(select(User).where(User.email == settings.owner_email))
    created_space = None
    if user is None:
        user = User(
            email=settings.owner_email,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            display_name=settings.owner_name,
            timezone=settings.owner_timezone,
        )
        db.add(user)
        db.flush()
        created_space = create_personal_space(db, user)
    if not user.is_active:
        raise HTTPException(403, "The owner account is inactive")
    try:
        payload = issue_tokens(user, db)
        db.commit()
    except Exception:
        db.rollback()
        raise
    payload["user"] = UserView.model_validate(user).model_dump(mode="json")
    if created_space is not None:
        payload["space_id"] = str(created_space.id)
    return payload
