from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import User
from app.modules.areas import service
from app.modules.areas.schemas import AreaIn, AreaPatch, AreaReorder

router = APIRouter(tags=["Areas"])


@router.get("/spaces/{space_id}/life-areas")
def areas(
    space_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    include_archived: bool = False,
):
    return service.areas(space_id, db, user, include_archived)


@router.get("/spaces/{space_id}/life-areas/{item_id}")
def get_area(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.get_area(space_id, item_id, db, user)


@router.put("/spaces/{space_id}/life-areas/reorder")
def reorder_areas(
    space_id: UUID,
    data: AreaReorder,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.reorder_areas(space_id, data, db, user)


@router.post("/spaces/{space_id}/life-areas", status_code=201)
def create_area(
    space_id: UUID, data: AreaIn, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.create_area(space_id, data, db, user)


@router.patch("/spaces/{space_id}/life-areas/{item_id}")
def update_area(
    space_id: UUID,
    item_id: UUID,
    data: AreaPatch,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return service.update_area(space_id, item_id, data, db, user)


@router.delete("/spaces/{space_id}/life-areas/{item_id}", status_code=204)
def archive_area(
    space_id: UUID, item_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return service.archive_area(space_id, item_id, db, user)
