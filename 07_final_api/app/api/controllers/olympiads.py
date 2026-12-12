from fastapi import HTTPException, Response
from sqlalchemy import extract, func
from sqlmodel import select

from app.core.journal import record_event
from app.models.attachment import Attachment
from app.models.olympiad import Olympiad
from app.models.participation import Participation
from app.records import insert_record, update_fields
from app.schemas.api_model import has_invalid_text
from app.schemas.olympiad_update import OlympiadUpdate
from app.services import check_draft, check_teacher, get_olympiad


def filter_olympiads(year, search=None):
    conditions = []
    if year is not None:
        conditions.append(extract("year", Olympiad.start_date) == year)
    if search:
        if has_invalid_text(search):
            raise HTTPException(422, "Некорректный текст поиска")
        conditions.append(func.strpos(func.lower(Olympiad.title), func.lower(search)) > 0)
    return conditions


def ordered_olympiads(conditions):
    return select(Olympiad).where(*conditions).order_by(Olympiad.start_date, Olympiad.id)


async def list_olympiads(year, db):
    return (await db.scalars(ordered_olympiads(filter_olympiads(year)))).all()


async def list_olympiads_v2(year, search, page, page_size, db):
    conditions = filter_olympiads(year, search)
    total = await db.scalar(select(func.count()).select_from(Olympiad).where(*conditions))
    offset = (page - 1) * page_size
    items = []
    if offset < total:
        items = (await db.scalars(
            ordered_olympiads(conditions).offset(offset).limit(page_size)
        )).all()
    return {"items": items, "total": total, "page": page, "page_size": page_size}


async def olympiad_detail(olympiad_id, db):
    return await get_olympiad(db, olympiad_id)


async def create_olympiad(data, user, db):
    await check_teacher(db, data.teacher_id)
    item = await insert_record(db, Olympiad(**data.model_dump()))
    record_event(db, user, "create", "olympiad", item.id)
    return item


async def patch_olympiad(olympiad_id, data, user, db):
    item = await get_olympiad(db, olympiad_id, lock=True)
    check_draft(item)
    values = data.model_dump(exclude_unset=True)
    if "teacher_id" in values:
        await check_teacher(db, values["teacher_id"])
    if values.get("end_date", item.end_date) < values.get("start_date", item.start_date):
        raise HTTPException(422, "Окончание не может быть раньше начала")
    update_fields(item, values)
    record_event(db, user, "update", "olympiad", item.id)
    return item


async def replace_olympiad(olympiad_id, data, user, db):
    return await patch_olympiad(olympiad_id, OlympiadUpdate(**data.model_dump()), user, db)


async def delete_olympiad(olympiad_id, user, db):
    item = await get_olympiad(db, olympiad_id, lock=True)
    check_draft(item)
    linked = await db.scalar(select(
        select(Participation.id).where(Participation.olympiad_id == item.id).exists()
        | select(Attachment.id).where(Attachment.olympiad_id == item.id).exists()
    ))
    if linked:
        raise HTTPException(409, "Сначала удалите записи участия и документы")
    await db.delete(item)
    record_event(db, user, "delete", "olympiad", item.id)
    return Response(status_code=204)
