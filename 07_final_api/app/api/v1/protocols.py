from app.api.controllers import protocols as controller
from app.validation import Id
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.models.user import User
from app.schemas.protocol_update import ProtocolUpdate
from app.schemas.olympiad_read import OlympiadRead
from app.schemas.protocol_read import ProtocolRead
from app.schemas.status_read import StatusRead
from app.security import require_admin, require_staff
from app.rate_limit import RateLimitedRoute

router = APIRouter(route_class=RateLimitedRoute, tags=["Протоколы и отчёты"])
REPORT_RESPONSE = {
    200: {
        "description": "Документ Word или Excel",
        "content": {
            media: {"schema": {"type": "string", "format": "binary"}}
            for media in (
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    }
}


@router.get(
    "/protocols",
    response_model=list[OlympiadRead],
    summary="Состояния протоколов (служебный список)",
)
async def list_protocols(
    user: User = Depends(require_staff), db: AsyncSession = Depends(get_db)
):
    return await controller.list_protocols(user, db)


@router.get(
    "/olympiads/{olympiad_id}/protocol",
    response_model=ProtocolRead,
    summary="Опубликованный протокол (общедоступный)",
)
async def public_protocol(olympiad_id: Id, db: AsyncSession = Depends(get_db)):
    return await controller.public_protocol(olympiad_id, db)


@router.get(
    "/olympiads/{olympiad_id}/protocol-draft",
    response_model=ProtocolRead,
    summary="Просмотреть служебный протокол",
)
async def private_protocol(
    olympiad_id: Id, user: User = Depends(require_staff), db: AsyncSession = Depends(get_db)
):
    return await controller.private_protocol(olympiad_id, user, db)


@router.patch(
    "/olympiads/{olympiad_id}/protocol",
    response_model=StatusRead,
    summary="Подготовить, отозвать или опубликовать протокол",
)
async def set_protocol_status(
    olympiad_id: Id,
    data: ProtocolUpdate,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await controller.set_protocol_status(olympiad_id, data, user, db)


@router.get(
    "/olympiads/{olympiad_id}/reports/protocol",
    response_class=Response,
    responses=REPORT_RESPONSE,
    summary="Скачать протокол Word или Excel",
)
async def export_protocol(
    olympiad_id: Id,
    file_format: str = Query(default="docx", alias="format"),
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await controller.export_protocol(olympiad_id, file_format, user, db)


@router.get(
    "/reports/annual",
    response_class=Response,
    responses=REPORT_RESPONSE,
    summary="Годовой отчёт по опубликованным результатам",
)
async def annual_report(
    year: int = Query(ge=2000, le=2100),
    file_format: str = Query(default="xlsx", alias="format"),
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    return await controller.annual_report(year, file_format, user, db)
