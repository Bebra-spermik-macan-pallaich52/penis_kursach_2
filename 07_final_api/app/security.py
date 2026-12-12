import hashlib
import hmac
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.config import JWT_SECRET
from app.create_token import token_digest
from app.db.session import get_db
from app.models.auth_session import AuthSession
from app.models.user import User

oauth2 = OAuth2PasswordBearer(tokenUrl="auth/token")
optional_oauth2 = OAuth2PasswordBearer(tokenUrl="auth/token", auto_error=False)
password_hasher = PasswordHasher()


def hash_password(password):
    return password_hasher.hash(password)


def verify_password(password, stored):
    if isinstance(stored, str) and stored.startswith("$argon2"):
        try:
            return password_hasher.verify(stored, password)
        except (InvalidHashError, VerificationError):
            return False
    try:
        method, salt, expected = stored.split("$")
        if method != "pbkdf2_sha256":
            return False
        value = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 600000)
        return hmac.compare_digest(value.hex(), expected)
    except (ValueError, AttributeError):
        return False


def session_error():
    return HTTPException(401, "Войдите в систему повторно", headers={"WWW-Authenticate": "Bearer"})


def decode_session_token(token, token_type):
    try:
        payload = jwt.decode(
            token, JWT_SECRET, algorithms=["HS256"],
            options={"require": ["sub", "exp", "iat", "ver", "jti"]},
        )
        user_id, version = int(payload["sub"]), payload["ver"]
        if not (1 <= user_id <= 2**31 - 1 and type(version) is int and 0 <= version <= 2**31 - 1):
            raise session_error()
        if payload.get("type", "access") != token_type:
            raise session_error()
        family = UUID(payload["sid"]) if "sid" in payload else None
        if token_type == "refresh" and family is None:
            raise session_error()
        return user_id, version, family
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError, AttributeError):
        raise session_error() from None


async def authenticate_access(db, token):
    user_id, version, family = decode_session_token(token, "access")
    user = await db.scalar(
        select(User).join(AuthSession, AuthSession.user_id == User.id).where(
            User.id == user_id, User.token_version == version, User.is_active,
            AuthSession.token_hash == token_digest(token), AuthSession.token_type == "access",
            AuthSession.session_id == family, AuthSession.expires_at > func.now(),
        )
    )
    if user is None:
        raise session_error()
    return user


async def get_current_user(token: str = Depends(oauth2), db: AsyncSession = Depends(get_db)):
    return await authenticate_access(db, token)


async def require_staff(user: User = Depends(get_current_user)):
    if user.role not in ("admin", "teacher"):
        raise HTTPException(403, "Нужны права преподавателя или администратора")
    return user


async def require_admin(user: User = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Нужны права администратора")
    return user
