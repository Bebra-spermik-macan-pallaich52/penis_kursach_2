from app.api.controllers import olympiads as controller
from app.validation import Id
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.models.user import User
from app.schemas.olympiad_create import OlympiadCreate
from app.schemas.olympiad_update import OlympiadUpdate
from app.schemas.olympiad_read import OlympiadRead
from app.security import require_admin
from app.rate_limit import RateLimitedRoute

router = APIRouter(route_class=RateLimitedRoute, tags=["Олимпиады"])


@router.get(
    "/olympiads", response_model=list[OlympiadRead], summary="Все олимпиады, фильтр по году"
)
async def list_olympiads(
    year: int | None = Query(default=None, ge=2000, le=2100), db: AsyncSession = Depends(get_db)
):
    return await controller.list_olympiads(year, db)


@router.get("/olympiads/{olympiad_id}", response_model=OlympiadRead, summary="Карточка олимпиады")
async def olympiad_detail(olympiad_id: Id, db: AsyncSession = Depends(get_db)):
    return await controller.olympiad_detail(olympiad_id, db)


@router.post(
    "/olympiads", response_model=OlympiadRead, status_code=201, summary="Создать олимпиаду"
)
async def create_olympiad(
    data: OlympiadCreate, user: User = Depends(require_admin), db: AsyncSession = Depends(get_db)
):
    return await controller.create_olympiad(data, user, db)


@router.patch(
    "/olympiads/{olympiad_id}", response_model=OlympiadRead, summary="Изменить поля карточки"
)
async def patch_olympiad(
    olympiad_id: Id,
    data: OlympiadUpdate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    return await controller.patch_olympiad(olympiad_id, data, user, db)


@router.put(
    "/olympiads/{olympiad_id}", response_model=OlympiadRead, summary="Заменить данные карточки"
)
async def replace_olympiad(
    olympiad_id: Id,
    data: OlympiadCreate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    return await controller.replace_olympiad(olympiad_id, data, user, db)


@router.delete("/olympiads/{olympiad_id}", status_code=204, summary="Удалить пустую олимпиаду")
async def delete_olympiad(
    olympiad_id: Id, user: User = Depends(require_admin), db: AsyncSession = Depends(get_db)
):
    return await controller.delete_olympiad(olympiad_id, user, db)
