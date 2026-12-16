from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import authorized_space
from app.models import Space, User


def _space(space_id: UUID, db: Session, user: User) -> Space:
    authorized_space(space_id, user, db)
    return db.get(Space, space_id)


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Resource conflicts with existing data") from exc
    except Exception:
        db.rollback()
        raise
