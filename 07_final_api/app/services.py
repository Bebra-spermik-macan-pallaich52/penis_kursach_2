from fastapi import HTTPException

from app.models.olympiad import Olympiad
from app.models.user import User


async def get_user(db, user_id, *, lock=False):
    user = await db.get(User, user_id, with_for_update=lock, populate_existing=lock)
    if user is None:
        raise HTTPException(404, "Пользователь не найден")
    return user


async def get_olympiad(db, olympiad_id, lock=False):
    item = await db.get(Olympiad, olympiad_id, with_for_update=lock, populate_existing=lock)
    if item is None:
        raise HTTPException(404, "Олимпиада не найдена")
    return item


def check_owner(olympiad, user):
    if user.role != "admin" and olympiad.teacher_id != user.id:
        raise HTTPException(403, "Это олимпиада другого преподавателя")


def check_draft(olympiad):
    if olympiad.protocol_status != "draft":
        raise HTTPException(409, "Изменения доступны только при статусе draft")


async def check_teacher(db, teacher_id):
    teacher = await db.get(User, teacher_id)
    if not teacher or teacher.role != "teacher" or not teacher.is_active:
        raise HTTPException(422, "Ответственным должен быть действующий преподаватель")
