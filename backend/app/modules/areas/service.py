from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.resources import _commit, _event, _space
from app.models import LifeArea, User
from app.modules.areas.schemas import AreaIn, AreaPatch, AreaReorder


def areas(space_id: UUID, db: Session, user: User, include_archived: bool):
    _space(space_id, db, user)
    q = select(LifeArea).where(LifeArea.space_id == space_id)
    if not include_archived:
        q = q.where(LifeArea.archived_at.is_(None))
    return db.scalars(q.order_by(LifeArea.sort_order, LifeArea.name)).all()


def get_area(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    area = db.scalar(select(LifeArea).where(LifeArea.id == item_id, LifeArea.space_id == space_id))
    if area is None:
        raise HTTPException(404, "Life area not found")
    return area


def reorder_areas(space_id: UUID, data: AreaReorder, db: Session, user: User):
    _space(space_id, db, user)
    areas_by_id = {
        area.id: area
        for area in db.scalars(select(LifeArea).where(LifeArea.space_id == space_id)).all()
    }
    if set(data.area_ids) != set(areas_by_id):
        raise HTTPException(422, "Provide every life area exactly once")
    for position, area_id in enumerate(data.area_ids):
        areas_by_id[area_id].sort_order = position
        _event(db, space_id, user.id, "life_area", area_id, "reordered")
    _commit(db)
    return db.scalars(
        select(LifeArea).where(LifeArea.space_id == space_id).order_by(LifeArea.sort_order)
    ).all()


def create_area(space_id: UUID, data: AreaIn, db: Session, user: User):
    _space(space_id, db, user)
    row = LifeArea(id=uuid4(), space_id=space_id, **data.model_dump())
    db.add(row)
    _event(db, space_id, user.id, "life_area", row.id, "created")
    _commit(db)
    db.refresh(row)
    return row


def update_area(space_id: UUID, item_id: UUID, data: AreaPatch, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(select(LifeArea).where(LifeArea.id == item_id, LifeArea.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Life area not found")
    values = data.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(422, "Provide at least one field")
    for k, v in values.items():
        setattr(row, k, v)
    _event(db, space_id, user.id, "life_area", row.id, "updated")
    _commit(db)
    return row


def archive_area(space_id: UUID, item_id: UUID, db: Session, user: User):
    _space(space_id, db, user)
    row = db.scalar(select(LifeArea).where(LifeArea.id == item_id, LifeArea.space_id == space_id))
    if row is None:
        raise HTTPException(404, "Life area not found")
    row.archived_at = datetime.now(UTC)
    _event(db, space_id, user.id, "life_area", row.id, "archived")
    _commit(db)
