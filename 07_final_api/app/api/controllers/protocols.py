import asyncio
from datetime import date

from fastapi import HTTPException
from sqlalchemy import extract, func, or_
from sqlmodel import select

from app.api.controllers.participations import participation_data
from app.core.journal import record_event
from app.models.olympiad import Olympiad
from app.models.participation import Participation
from app.models.user import User
from app.reports import RESULT_NAMES, make_report
from app.services import check_owner, get_olympiad


async def protocol_rows(db, olympiad_id):
    return (await db.execute(
        select(Participation, User.full_name)
        .join(User, User.id == Participation.student_id)
        .where(Participation.olympiad_id == olympiad_id)
        .order_by(Participation.score.desc().nulls_last(), Participation.id)
    )).all()


async def protocol_data(db, item):
    return {
        "olympiadId": item.id,
        "title": item.title,
        "status": item.protocol_status,
        "participants": [participation_data(row, name) for row, name in await protocol_rows(db, item.id)],
    }


async def list_protocols(user, db):
    query = select(Olympiad).order_by(Olympiad.id)
    if user.role == "teacher":
        query = query.where(Olympiad.teacher_id == user.id)
    return (await db.scalars(query)).all()


async def public_protocol(olympiad_id, db):
    item = await get_olympiad(db, olympiad_id)
    if item.protocol_status != "published":
        raise HTTPException(404, "Протокол ещё не опубликован")
    return await protocol_data(db, item)


async def private_protocol(olympiad_id, user, db):
    item = await get_olympiad(db, olympiad_id)
    check_owner(item, user)
    return await protocol_data(db, item)


async def set_protocol_status(olympiad_id, data, user, db):
    item = await get_olympiad(db, olympiad_id, lock=True)
    check_owner(item, user)
    if data.status == "published" and user.role != "admin":
        raise HTTPException(403, "Публикует только администратор")
    if (item.protocol_status, data.status) not in {
        ("draft", "prepared"), ("prepared", "draft"), ("prepared", "published"),
    }:
        raise HTTPException(409, "Недопустимый переход статуса протокола")
    if data.status == "prepared":
        if item.end_date > date.today():
            raise HTTPException(409, "Олимпиада ещё не завершена")
        total, missing = (await db.execute(
            select(func.count(), func.count().filter(or_(
                Participation.score.is_(None), Participation.result.is_(None),
            )))
            .select_from(Participation)
            .where(Participation.olympiad_id == item.id)
        )).one()
        if not total or missing:
            raise HTTPException(409, "Укажите баллы и результат каждого участника")
    item.protocol_status = data.status
    record_event(db, user, f"protocol_{data.status}", "olympiad", item.id)
    return {"status": data.status}


async def export_protocol(olympiad_id, file_format, user, db):
    item = await get_olympiad(db, olympiad_id)
    check_owner(item, user)
    rows = [
        [number, name, float(row.score) if row.score is not None else "—",
         RESULT_NAMES.get(row.result, "Не определён")]
        for number, (row, name) in enumerate(await protocol_rows(db, item.id), 1)
    ]
    title = f"Протокол: {item.title}. Статус: {item.protocol_status}"
    return await asyncio.to_thread(
        make_report, title, ["№", "ФИО", "Баллы", "Результат"], rows, file_format, f"protocol_{item.id}",
    )


async def annual_report(year, file_format, user, db):
    rows = (await db.execute(
        select(Olympiad.title, Olympiad.start_date, User.full_name, Participation.score, Participation.result)
        .join(Participation, Participation.olympiad_id == Olympiad.id)
        .join(User, User.id == Participation.student_id)
        .where(extract("year", Olympiad.start_date) == year, Olympiad.protocol_status == "published")
        .order_by(Olympiad.start_date, Olympiad.id, Participation.id)
    )).all()
    data = [
        [title, start_date.isoformat(), name, float(score), RESULT_NAMES[result]]
        for title, start_date, name, score, result in rows
    ]
    return await asyncio.to_thread(
        make_report, f"Участие студентов в олимпиадах за {year} год. Записей участия: {len(data)}",
        ["Олимпиада", "Дата", "ФИО", "Баллы", "Результат"], data, file_format, f"annual_{year}",
    )
