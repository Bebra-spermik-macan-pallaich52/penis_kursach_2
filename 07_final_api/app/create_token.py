from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

import jwt
from sqlalchemy import delete, func

from app.config import JWT_SECRET, REFRESH_DAYS, TOKEN_MINUTES
from app.models.auth_session import AuthSession


def token_digest(token):
    return sha256(token.encode("ascii")).digest()


def create_token(user, *, now=None, token_type="access", session_id=None):
    if now is None:
        now = datetime.now(timezone.utc)
    lifetime = timedelta(days=REFRESH_DAYS) if token_type == "refresh" else timedelta(minutes=TOKEN_MINUTES)
    claims = {
        "sub": str(user.id),
        "ver": user.token_version,
        "iat": now,
        "exp": now + lifetime,
        "jti": uuid4().hex,
        "type": token_type,
    }
    if session_id is not None:
        claims["sid"] = str(session_id)
    return jwt.encode(claims, JWT_SECRET, algorithm="HS256")


async def issue_token(db, user, *, now=None, token_type="access", session_id=None):
    now = (now or datetime.now(timezone.utc)).replace(microsecond=0)
    token = create_token(user, now=now, token_type=token_type, session_id=session_id)
    lifetime = timedelta(days=REFRESH_DAYS) if token_type == "refresh" else timedelta(minutes=TOKEN_MINUTES)
    db.add(AuthSession(
        token_hash=token_digest(token), user_id=user.id, expires_at=now + lifetime,
        token_type=token_type, session_id=session_id,
    ))
    return token


async def issue_pair(db, user):
    await db.execute(delete(AuthSession).where(
        AuthSession.user_id == user.id, AuthSession.expires_at <= func.now()
    ))
    session_id = uuid4()
    return {
        "access_token": await issue_token(db, user, session_id=session_id),
        "refresh_token": await issue_token(db, user, token_type="refresh", session_id=session_id),
        "token_type": "bearer",
    }
