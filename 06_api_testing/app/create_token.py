from datetime import datetime, timedelta, timezone
import hashlib
from uuid import uuid4

import jwt

from app.config import JWT_SECRET, TOKEN_MINUTES


def token_digest(token):
    return hashlib.sha256(token.encode("ascii")).digest()


def create_token(user, *, now=None):
    if now is None:
        now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user.id),
            "ver": user.token_version,
            "iat": now,
            "exp": now + timedelta(minutes=TOKEN_MINUTES),
            "jti": uuid4().hex,
        },
        JWT_SECRET,
        algorithm="HS256",
    )


async def issue_token(db, user, *, now=None):
    if now is None:
        now = datetime.now(timezone.utc)
    now = now.replace(microsecond=0)
    token = create_token(user, now=now)
    await db.execute(
        "DELETE FROM auth_sessions WHERE user_id = $1 AND expires_at <= CURRENT_TIMESTAMP",
        user.id,
    )
    await db.execute(
        "INSERT INTO auth_sessions (token_hash, user_id, expires_at) VALUES ($1, $2, $3)",
        token_digest(token), user.id, now + timedelta(minutes=TOKEN_MINUTES),
    )
    return token
