from app.api.controllers import participations as controller
from app.validation import Id
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.models.user import User
from app.schemas.result_update import ResultUpdate
from app.schemas.participation_read import ParticipationRead
from app.schemas.my_participation_read import MyParticipationRead
from app.security import get_current_user, require_staff
from app.rate_limit import RateLimitedRoute

router = APIRouter(route_class=RateLimitedRoute, tags=["Участие и результаты"])


@router.post(
    "/olympiads/{olympiad_id}/participations",
    response_model=ParticipationRead,
    status_code=201,
    summary="Записаться на олимпиаду",
)
async def enroll(
    olympiad_id: Id, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    return await controller.enroll(olympiad_id, user, db)


@router.get(
    "/users/me/participations",
    response_model=list[MyParticipationRead],
    summary="Свои заявки и опубликованные результаты",
)
async def my_participations(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    return await controller.my_participations(user, db)


@router.get(
    "/olympiads/{olympiad_id}/participations",
    response_model=list[ParticipationRead],
    summary="Заявки для ответственного преподавателя",
)
async def list_participations(
    olympiad_id: Id, user: User = Depends(require_staff), db: AsyncSession = Depends(get_db)
):
    return await controller.list_participations(olympiad_id, user, db)


@router.put(
    "/participations/{participation_id}/result",
    response_model=ParticipationRead,
    summary="Записать баллы и результат",
)
async def update_result(
    participation_id: Id,
    data: ResultUpdate,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await controller.update_result(participation_id, data, user, db)


@router.delete(
    "/participations/{participation_id}",
    status_code=204,
    summary="Удалить заявку до подготовки протокола",
)
async def cancel(
    participation_id: Id,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await controller.cancel(participation_id, user, db)
