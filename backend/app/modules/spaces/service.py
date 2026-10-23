from uuid import UUID

from sqlalchemy.orm import Session

from app.common.resources import _space
from app.models import LifeArea, Space, SpaceMember, User

DEFAULT_AREAS = [
    ("Work", "work", "briefcase"),
    ("Education", "education", "book"),
    ("Health & Fitness", "health-fitness", "dumbbell"),
    ("Home", "home", "house"),
    ("Personal", "personal", "sparkles"),
]


def create_personal_space(db: Session, user: User) -> Space:
    space = Space(name=f"{user.display_name}'s space", owner_id=user.id, kind="personal")
    db.add(space)
    db.flush()
    db.add(SpaceMember(space_id=space.id, user_id=user.id, role="owner"))
    db.add_all(
        [
            LifeArea(space_id=space.id, name=name, slug=slug, icon=icon, sort_order=index)
            for index, (name, slug, icon) in enumerate(DEFAULT_AREAS)
        ]
    )
    return space


def get_personal_space(db: Session, user: User) -> Space:
    from sqlalchemy import select

    space = db.scalar(select(Space).where(Space.owner_id == user.id, Space.kind == "personal"))
    if space is None:
        from fastapi import HTTPException

        raise HTTPException(404, "Personal space not found")
    return space


def list_spaces(db: Session, user: User) -> list[Space]:
    from sqlalchemy import select

    return list(
        db.scalars(select(Space).join(SpaceMember).where(SpaceMember.user_id == user.id)).all()
    )


def get_spaces(db: Session, user: User) -> list[Space]:
    return list_spaces(db, user)


def get_space(space_id: UUID, db: Session, user: User) -> Space:
    return _space(space_id, db, user)
