from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
import pytest

from app.config import JWT_SECRET
from app.create_token import issue_token, token_digest
from app.db.session import session_scope
from app.runtime import run

from tests.test_sessions import CREDENTIALS, bearer


def test_refresh_survives_expired_access(client, accounts, db):
    async def create_expired_pair():
        family = uuid4()
        now = datetime.now(timezone.utc) - timedelta(hours=2)
        async with session_scope() as db:
            return (
                await issue_token(db, accounts["student"], now=now, session_id=family),
                await issue_token(db, accounts["student"], now=now, session_id=family, token_type="refresh"),
            )

    access_token, refresh_token = run(create_expired_pair())
    assert client.get("/api/v1/users/me", headers=bearer(access_token)).status_code == 401
    assert client.get("/api/v1/users/me", headers=bearer(refresh_token)).status_code == 401
    lookup = "SELECT session_id, expires_at, token_type FROM auth_sessions WHERE token_hash = $1"
    refresh_row = db.fetch_one(lookup, (token_digest(refresh_token),))
    assert refresh_row["token_type"] == "refresh"
    family = refresh_row["session_id"]
    assert family is not None
    assert db.fetch_one(lookup, (token_digest(access_token),))["session_id"] == family
    for version in ("v1", "v2"):
        refreshed = client.post(f"/api/{version}/auth/refresh", json={"refresh_token": refresh_token})
        assert refreshed.status_code == 200
        assert refreshed.json()["refresh_token"] == refresh_token
        access = refreshed.json()["access_token"]
        access_row = db.fetch_one(lookup, (token_digest(access),))
        assert access_row["token_type"] == "access"
        assert access_row["session_id"] == family
        assert db.fetch_one(lookup, (token_digest(refresh_token),)) == refresh_row
        assert db.fetch_one(lookup, (token_digest(access_token),)) is None
        assert client.get(f"/api/{version}/users/me", headers=bearer(access)).status_code == 200


@pytest.mark.parametrize("reason", ["signature_expired", "database_expired"])
def test_expired_refresh_cannot_issue_access(client, accounts, db, reason):
    async def expired_token():
        async with session_scope() as connection:
            return await issue_token(
                connection, accounts["student"], now=datetime.now(timezone.utc) - timedelta(days=8),
                session_id=uuid4(), token_type="refresh",
            )

    if reason == "signature_expired":
        refresh = run(expired_token())
        db.execute("UPDATE auth_sessions SET expires_at = now() + interval '1 minute'")
    else:
        response = client.post("/api/v2/auth/login", data=CREDENTIALS)
        assert response.status_code == 200
        refresh = response.json()["refresh_token"]
        db.execute("UPDATE auth_sessions SET expires_at = now() WHERE token_type = 'refresh'")
    assert client.post("/api/v2/auth/refresh", json={"refresh_token": refresh}).status_code == 401


def test_token_types_and_refresh_lifetime(client, accounts):
    response = client.post("/api/v2/auth/login", data=CREDENTIALS)
    assert response.status_code == 200
    pair = response.json()
    claims = jwt.decode(pair["refresh_token"], JWT_SECRET, algorithms=["HS256"])
    assert claims["type"] == "refresh"
    assert claims["exp"] - claims["iat"] == int(timedelta(days=7).total_seconds())
    assert client.post("/api/v2/auth/refresh", json={"refresh_token": pair["access_token"]}).status_code == 401
