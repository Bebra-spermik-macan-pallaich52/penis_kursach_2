from sqlalchemy import delete, func, update

from app.create_token import issue_token, token_digest
from app.models.auth_session import AuthSession
from app.models.user import User
from app.security import decode_session_token, session_error


async def clear_sessions(db, user_id):
    await db.execute(delete(AuthSession).where(AuthSession.user_id == user_id))


async def revoke_sessions(db, user):
    updated = await db.scalar(update(User).where(
        User.id == user.id, User.token_version == user.token_version, User.is_active,
    ).values(token_version=User.token_version + 1).returning(User))
    if updated is None:
        raise session_error()
    await clear_sessions(db, user.id)
    return updated


async def refresh_token(db, user):
    updated = await revoke_sessions(db, user)
    return await issue_token(db, updated)


async def refresh_access(db, token):
    user_id, version, family = decode_session_token(token, "refresh")
    user = await db.get(User, user_id, with_for_update=True, populate_existing=True)
    if user is None or not user.is_active or user.token_version != version:
        raise session_error()
    # Lock the account first, matching the order used by logout and password changes.
    refresh = await db.get(AuthSession, token_digest(token))
    if refresh is None or refresh.user_id != user_id or refresh.session_id != family or refresh.token_type != "refresh":
        raise session_error()
    if refresh.expires_at <= await db.scalar(func.clock_timestamp()):
        raise session_error()

    # A stable refresh token can be used repeatedly. Access tokens already issued
    # to this session remain valid until their short expiry, including during concurrent refreshes.
    await db.execute(delete(AuthSession).where(
        AuthSession.session_id == family, AuthSession.expires_at <= func.now(),
    ))
    return user, {
        "access_token": await issue_token(db, user, session_id=family),
        "refresh_token": token,
        "token_type": "bearer",
    }
