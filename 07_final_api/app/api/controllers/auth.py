import asyncio
import re

from fastapi import HTTPException
from sqlmodel import select

from app.core.journal import record_event
from app.create_token import issue_pair
from app.models.user import User
from app.records import update_fields
from app.refresh_token import refresh_access, refresh_token, revoke_sessions
from app.schemas.api_model import has_invalid_text
from app.security import authenticate_access, hash_password, session_error, verify_password


def invalid_credentials():
    return HTTPException(
        401, "Неверный логин или пароль", headers={"WWW-Authenticate": "Bearer"}
    )


async def login(form, db):
    if (
        not re.fullmatch("[a-zA-Z0-9_]{3,50}", form.username)
        or not 1 <= len(form.password) <= 128
        or has_invalid_text(form.password)
    ):
        raise invalid_credentials()
    user = await db.scalar(select(User).where(User.username == form.username))
    if not user or not user.is_active:
        raise invalid_credentials()
    password_hash = user.password_hash
    if not await asyncio.to_thread(verify_password, form.password, password_hash):
        raise invalid_credentials()

    user = await db.get(User, user.id, with_for_update=True, populate_existing=True)
    if user is None or not user.is_active or user.password_hash != password_hash:
        raise invalid_credentials()
    record_event(db, user, "login", "user", user.id)
    return await issue_pair(db, user)


async def renew_token(data, access_token, db):
    if data is not None:
        user, tokens = await refresh_access(db, data.refresh_token)
    elif access_token:
        user = await authenticate_access(db, access_token)
        tokens = {"access_token": await refresh_token(db, user), "token_type": "bearer"}
    else:
        raise session_error()
    record_event(db, user, "refresh", "user", user.id)
    return tokens


async def update_profile(data, user, db):
    values = data.model_dump(exclude_unset=True)
    if "email" in values:
        values["email"] = str(values["email"]).lower()
    update_fields(user, values)
    record_event(db, user, "update_profile", "user", user.id)
    return user


async def change_password(data, user, db):
    if not await asyncio.to_thread(verify_password, data.old_password, user.password_hash):
        raise HTTPException(400, "Текущий пароль неверен")
    password_hash = await asyncio.to_thread(hash_password, data.new_password)
    updated_user = await revoke_sessions(db, user)
    updated_user.password_hash = password_hash
    record_event(db, user, "change_password", "user", user.id)
    return {"message": "Пароль изменён. Войдите повторно"}


async def logout(user, db):
    await revoke_sessions(db, user)
    record_event(db, user, "logout", "user", user.id)
    return {"message": "Все токены пользователя отозваны"}
