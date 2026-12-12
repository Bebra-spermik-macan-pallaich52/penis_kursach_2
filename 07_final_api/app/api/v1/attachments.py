from app.api.controllers import attachments as controller
from app.validation import Id
from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.models.user import User
from app.schemas.attachment_read import AttachmentRead
from app.security import require_staff
from app.rate_limit import RateLimitedRoute

router = APIRouter(route_class=RateLimitedRoute, tags=["Документы и бланки"])


@router.get(
    "/olympiads/{olympiad_id}/attachments",
    response_model=list[AttachmentRead],
    summary="Положение и бланки; задания прошлых лет",
)
async def list_files(olympiad_id: Id, db: AsyncSession = Depends(get_db)):
    return await controller.list_files(olympiad_id, db)


@router.get(
    "/attachments/{attachment_id}",
    response_class=FileResponse,
    responses={
        200: {
            "content": {
                "application/octet-stream": {"schema": {"type": "string", "format": "binary"}}
            }
        }
    },
    summary="Скачать общедоступный документ",
)
async def download(attachment_id: Id, db: AsyncSession = Depends(get_db)):
    return await controller.download(attachment_id, db)


@router.get(
    "/olympiads/{olympiad_id}/attachments/manage",
    response_model=list[AttachmentRead],
    summary="Все файлы ответственного преподавателя",
)
async def manage_files(
    olympiad_id: Id, user: User = Depends(require_staff), db: AsyncSession = Depends(get_db)
):
    return await controller.manage_files(olympiad_id, user, db)


@router.post(
    "/olympiads/{olympiad_id}/attachments",
    response_model=AttachmentRead,
    status_code=201,
    summary="Прикрепить файл",
)
async def upload(
    olympiad_id: Id,
    kind: str = Form(),
    title: str = Form(),
    file: UploadFile = File(),
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await controller.upload(olympiad_id, kind, title, file, user, db)


@router.put(
    "/attachments/{attachment_id}",
    response_model=AttachmentRead,
    summary="Заменить файл или название",
)
async def replace(
    attachment_id: Id,
    kind: str = Form(),
    title: str = Form(),
    file: UploadFile = File(),
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await controller.replace(attachment_id, kind, title, file, user, db)


@router.post(
    "/olympiads/{olympiad_id}/templates",
    response_model=AttachmentRead,
    status_code=201,
    summary="Создать положение или бланк Word из текста",
)
async def create_template(
    olympiad_id: Id,
    kind: str = Form(),
    title: str = Form(max_length=150),
    text: str = Form(min_length=1, max_length=10000),
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await controller.create_template(olympiad_id, kind, title, text, user, db)


@router.delete("/attachments/{attachment_id}", status_code=204, summary="Удалить документ")
async def delete_file(
    attachment_id: Id, user: User = Depends(require_staff), db: AsyncSession = Depends(get_db)
):
    return await controller.delete_file(attachment_id, user, db)
