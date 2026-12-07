from app.errors import log_error
from app.database import fetch_one
import hashlib
import hmac
import secrets
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from app.config import JWT_SECRET
from app.create_token import token_digest
from app.database import Database, get_db
from app.models.user import User

oauth2 = OAuth2PasswordBearer(tokenUrl="auth/token")


def hash_password(password):
    try:
        salt = secrets.token_hex(16)
        value = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 600000)
        return f"pbkdf2_sha256${salt}${value.hex()}"
    except Exception as error:
        log_error(error, "hash_password")
        raise


def verify_password(password, stored):
    try:
        method, salt, expected = stored.split("$")
        if method != "pbkdf2_sha256":
            return False
        value = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 600000)
        return hmac.compare_digest(value.hex(), expected)
    except (ValueError, TypeError):
        return False


async def get_current_user(token: str = Depends(oauth2), db: Database = Depends(get_db)):
    try:
        error = HTTPException(
            401, "Войдите в систему повторно", headers={"WWW-Authenticate": "Bearer"}
        )
        try:
            payload = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=["HS256"],
                options={"require": ["sub", "exp", "iat", "ver", "jti"]},
            )
            user_id = int(payload["sub"])
            version = payload["ver"]
            if not (1 <= user_id <= 2**31 - 1 and type(version) is int and 0 <= version <= 2**31 - 1):
                raise error
            row = await fetch_one(
                db,
                """
                SELECT u.* FROM users AS u
                JOIN auth_sessions AS s ON s.user_id = u.id
                WHERE s.token_hash = $1 AND u.id = $2 AND u.token_version = $3
                    AND u.is_active AND s.expires_at > CURRENT_TIMESTAMP
                """,
                (token_digest(token), user_id, version),
            )
        except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
            raise error
        if row is None:
            raise error
        return User(**row)
    except Exception as error:
        log_error(error, "get_current_user")
        raise


async def require_staff(user: User = Depends(get_current_user)):
    try:
        if user.role not in ("admin", "teacher"):
            raise HTTPException(403, "Нужны права преподавателя или администратора")
        return user
    except Exception as error:
        log_error(error, "require_staff")
        raise


async def require_admin(user: User = Depends(get_current_user)):
    try:
        if user.role != "admin":
            raise HTTPException(403, "Нужны права администратора")
        return user
    except Exception as error:
        log_error(error, "require_admin")
        raise
