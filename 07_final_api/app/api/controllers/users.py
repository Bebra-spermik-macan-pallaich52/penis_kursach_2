import asyncio

from fastapi import HTTPException
from sqlmodel import select

from app.core.journal import record_event
from app.models.user import User
from app.records import insert_user, update_fields
from app.refresh_token import clear_sessions
from app.security import hash_password
from app.services import get_user


async def users(user, db):
    return (await db.scalars(select(User).order_by(User.id))).all()


async def create_user(data, user, db):
    if user.role == "teacher" and data.role != "student":
        raise HTTPException(403, "Преподаватель создаёт только студентов")
    values = data.model_dump(exclude={"password"})
    values["email"] = str(values["email"]).lower()
    item = await insert_user(db, User(
        **values,
        password_hash=await asyncio.to_thread(hash_password, data.password),
        created_by=user.id,
    ))
    record_event(db, user, "create", "user", item.id)
    return item


async def update_user(user_id, data, user, db):
    values = data.model_dump(exclude_unset=True)
    revoke_tokens = "password" in values or "is_active" in values
    if "password" in values:
        values["password_hash"] = await asyncio.to_thread(hash_password, values.pop("password"))
    if "email" in values:
        values["email"] = str(values["email"]).lower()
    item = await get_user(db, user_id, lock=True)
    if item.id == user.id and data.is_active is False:
        raise HTTPException(409, "Нельзя заблокировать собственную учетную запись")
    update_fields(item, values)
    if revoke_tokens:
        item.token_version += 1
        await clear_sessions(db, user_id)
    record_event(db, user, "update", "user", user_id)
    return item
