from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import User
from app.modules.users.schemas import ProfileUpdate


def update_profile(db: Session, user: User, data: ProfileUpdate) -> User:
    values = data.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(422, "Provide at least one profile field")
    for key, value in values.items():
        setattr(user, key, value)
    try:
        db.commit()
        db.refresh(user)
    except Exception:
        db.rollback()
        raise
    return user
