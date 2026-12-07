from fastapi import HTTPException

from app.create_token import issue_token
from app.models.user import User


async def clear_sessions(db, user_id):
    await db.execute("DELETE FROM auth_sessions WHERE user_id = $1", user_id)


async def revoke_sessions(db, user):
    row = await db.fetch_one(
        """
        UPDATE users SET token_version = token_version + 1
        WHERE id = $1 AND token_version = $2 AND is_active RETURNING *
        """,
        user.id, user.token_version,
    )
    if row is None:
        raise HTTPException(
            401, "Сеанс уже завершён. Войдите повторно",
            headers={"WWW-Authenticate": "Bearer"},
        )
    await clear_sessions(db, user.id)
    return User(**row)


async def refresh_token(db, user):
    updated_user = await revoke_sessions(db, user)
    return await issue_token(db, updated_user)
