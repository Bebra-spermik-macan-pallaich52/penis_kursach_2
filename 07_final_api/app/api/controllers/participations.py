from datetime import date

from fastapi import HTTPException, Response
from sqlmodel import select

from app.core.journal import record_event
from app.models.olympiad import Olympiad
from app.models.participation import Participation
from app.models.user import User
from app.records import insert_record, update_fields
from app.services import check_draft, check_owner, get_olympiad, get_user


def participation_data(item, full_name, show_result=True):
    return {
        "id": item.id,
        "olympiadId": item.olympiad_id,
        "studentId": item.student_id,
        "fullName": full_name,
        "score": float(item.score) if item.score is not None and show_result else None,
        "result": item.result if show_result else None,
    }


async def get_participation(db, participation_id, *, locked=False):
    item = await db.get(Participation, participation_id, populate_existing=locked)
    if item is None:
        raise HTTPException(404, "Заявка не найдена")
    return item


async def enroll(olympiad_id, user, db):
    if user.role != "student":
        raise HTTPException(403, "Записываться может только студент")
    olympiad = await get_olympiad(db, olympiad_id, lock=True)
    check_draft(olympiad)
    if olympiad.end_date < date.today():
        raise HTTPException(409, "Приём заявок завершён")
    item = await insert_record(db, Participation(olympiad_id=olympiad.id, student_id=user.id))
    record_event(db, user, "enroll", "participation", item.id)
    return participation_data(item, user.full_name, False)


async def my_participations(user, db):
    rows = (await db.execute(
        select(Participation, Olympiad.title, Olympiad.protocol_status)
        .join(Olympiad, Olympiad.id == Participation.olympiad_id)
        .where(Participation.student_id == user.id)
        .order_by(Participation.id)
    )).all()
    return [
        {**participation_data(item, user.full_name, status == "published"),
         "title": title, "protocolStatus": status}
        for item, title, status in rows
    ]


async def list_participations(olympiad_id, user, db):
    check_owner(await get_olympiad(db, olympiad_id), user)
    rows = (await db.execute(
        select(Participation, User.full_name)
        .join(User, User.id == Participation.student_id)
        .where(Participation.olympiad_id == olympiad_id)
        .order_by(Participation.id)
    )).all()
    return [participation_data(item, name) for item, name in rows]


async def update_result(participation_id, data, user, db):
    item = await get_participation(db, participation_id)
    olympiad = await get_olympiad(db, item.olympiad_id, lock=True)
    check_owner(olympiad, user)
    check_draft(olympiad)
    item = await get_participation(db, participation_id, locked=True)
    update_fields(item, data.model_dump())
    record_event(db, user, "record_result", "participation", item.id)
    student = await get_user(db, item.student_id)
    return participation_data(item, student.full_name)


async def cancel(participation_id, user, db):
    item = await get_participation(db, participation_id)
    olympiad = await get_olympiad(db, item.olympiad_id, lock=True)
    item = await get_participation(db, participation_id, locked=True)
    if user.role == "student":
        if item.student_id != user.id:
            raise HTTPException(403, "Это заявка другого студента")
    else:
        check_owner(olympiad, user)
    check_draft(olympiad)
    await db.delete(item)
    record_event(db, user, "cancel", "participation", item.id)
    return Response(status_code=204)
