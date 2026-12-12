import asyncio
from datetime import date
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

from fastapi import HTTPException, Response
from fastapi.responses import FileResponse
from sqlmodel import select

from app.config import MAX_FILE_SIZE, STORAGE
from app.core.journal import record_event
from app.documents import make_docx
from app.errors import log_error
from app.models.attachment import Attachment
from app.records import insert_record, update_fields
from app.schemas.api_model import has_invalid_text
from app.services import check_owner, get_olympiad

KINDS = ("regulation", "task", "certificate", "award")
EXTENSIONS = (".pdf", ".docx", ".xlsx", ".png", ".jpg", ".jpeg", ".txt")


def validate_file(filename, content):
    try:
        extension = Path(filename).suffix.lower()
        if extension not in EXTENSIONS or not content:
            raise HTTPException(422, "Нужен непустой PDF, DOCX, XLSX, PNG, JPG или TXT")
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(413, "Размер файла превышает 5 МБ")
        valid = True
        if extension == ".pdf":
            valid = content.startswith(b"%PDF-")
        elif extension == ".png":
            valid = content.startswith(b"\x89PNG\r\n\x1a\n")
        elif extension in (".jpg", ".jpeg"):
            valid = content.startswith(b"\xff\xd8\xff")
        elif extension in (".docx", ".xlsx"):
            try:
                with ZipFile(BytesIO(content)) as archive:
                    expected = "word/document.xml" if extension == ".docx" else "xl/workbook.xml"
                    valid = (
                        expected in archive.namelist()
                        and sum((i.file_size for i in archive.infolist())) <= 20 * 1024 * 1024
                    )
            except BadZipFile:
                valid = False
        elif extension == ".txt":
            try:
                content.decode("utf-8")
            except UnicodeDecodeError:
                valid = False
        if not valid:
            raise HTTPException(422, "Содержимое файла не соответствует расширению")
        return extension
    except Exception as error:
        log_error(error, "validate_file")
        raise


async def store_file(db, user, olympiad_id, kind, title, filename, content, item=None):
    if any(has_invalid_text(value) for value in (kind, title, filename)):
        raise HTTPException(422, "Текст содержит недопустимые управляющие символы")
    if kind not in KINDS or not 1 <= len(title.strip()) <= 150:
        raise HTTPException(422, "Проверьте тип и название документа")
    filename = filename.replace("\\", "/").split("/")[-1]
    if len(filename) > 200:
        raise HTTPException(422, "Слишком длинное имя файла")
    extension = await asyncio.to_thread(validate_file, filename, content)
    await asyncio.to_thread(STORAGE.mkdir, parents=True, exist_ok=True)
    stored_name = uuid4().hex + extension
    path = STORAGE / stored_name
    old_name = item.stored_name if item else None
    values = {
        "kind": kind, "title": title.strip(), "original_name": filename, "stored_name": stored_name,
    }
    try:
        await asyncio.to_thread(path.write_bytes, content)
        if item is None:
            item = await insert_record(db, Attachment(olympiad_id=olympiad_id, **values))
            action = "upload"
        else:
            update_fields(item, values)
            action = "replace"
        record_event(db, user, action, "attachment", item.id)
        await db.commit()
    except Exception:
        await asyncio.to_thread(path.unlink, missing_ok=True)
        raise
    if old_name:
        await asyncio.to_thread((STORAGE / old_name).unlink, missing_ok=True)
    return item


async def get_attachment(db, attachment_id, *, locked=False):
    item = await db.get(Attachment, attachment_id, populate_existing=locked)
    if item is None:
        raise HTTPException(404, "Документ не найден")
    return item


async def attachments_for(db, olympiad_id, *, hide_tasks=False):
    query = select(Attachment).where(Attachment.olympiad_id == olympiad_id).order_by(Attachment.id)
    if hide_tasks:
        query = query.where(Attachment.kind != "task")
    return (await db.scalars(query)).all()


async def list_files(olympiad_id, db):
    olympiad = await get_olympiad(db, olympiad_id)
    return await attachments_for(db, olympiad_id, hide_tasks=olympiad.start_date.year >= date.today().year)


async def download(attachment_id, db):
    item = await get_attachment(db, attachment_id)
    olympiad = await get_olympiad(db, item.olympiad_id)
    if item.kind == "task" and olympiad.start_date.year >= date.today().year:
        raise HTTPException(404, "Доступны задания только прошлых лет")
    path = STORAGE / item.stored_name
    if not await asyncio.to_thread(path.is_file):
        raise HTTPException(404, "Файл отсутствует в хранилище")
    return FileResponse(
        path, filename=item.original_name, media_type="application/octet-stream",
        headers={"X-Content-Type-Options": "nosniff"},
    )


async def manage_files(olympiad_id, user, db):
    check_owner(await get_olympiad(db, olympiad_id), user)
    return await attachments_for(db, olympiad_id)


async def upload(olympiad_id, kind, title, file, user, db):
    content = await file.read(MAX_FILE_SIZE + 1)
    check_owner(await get_olympiad(db, olympiad_id, lock=True), user)
    return await store_file(db, user, olympiad_id, kind, title, file.filename or "", content)


async def replace(attachment_id, kind, title, file, user, db):
    content = await file.read(MAX_FILE_SIZE + 1)
    item = await get_attachment(db, attachment_id)
    check_owner(await get_olympiad(db, item.olympiad_id, lock=True), user)
    item = await get_attachment(db, attachment_id, locked=True)
    return await store_file(db, user, item.olympiad_id, kind, title, file.filename or "", content, item)


async def create_template(olympiad_id, kind, title, text, user, db):
    olympiad = await get_olympiad(db, olympiad_id, lock=True)
    check_owner(olympiad, user)
    if any(has_invalid_text(value) for value in (kind, title, text)):
        raise HTTPException(422, "Текст содержит недопустимые управляющие символы")
    if not text.strip():
        raise HTTPException(422, "Введите текст документа")
    content = await asyncio.to_thread(make_docx, title, olympiad.title, text)
    return await store_file(db, user, olympiad_id, kind, title, "template.docx", content)


async def delete_file(attachment_id, user, db):
    item = await get_attachment(db, attachment_id)
    check_owner(await get_olympiad(db, item.olympiad_id, lock=True), user)
    item = await get_attachment(db, attachment_id, locked=True)
    path = STORAGE / item.stored_name
    await db.delete(item)
    record_event(db, user, "delete", "attachment", attachment_id)
    await db.commit()
    await asyncio.to_thread(path.unlink, missing_ok=True)
    return Response(status_code=204)
