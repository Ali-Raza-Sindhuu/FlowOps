from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import current_user
from app.models import Space, User
from app.modules.spaces import service
from app.modules.spaces.schemas import SpaceView

router = APIRouter(tags=["Spaces"])


@router.get("/spaces", response_model=list[SpaceView])
def get_spaces(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[Space]:
    return service.get_spaces(db, user)


@router.get("/spaces/{space_id}", response_model=SpaceView)
def get_space(
    space_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
) -> Space:
    return service.get_space(space_id, db, user)
