from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from threading import Barrier

import jwt
import pytest

from app.config import JWT_SECRET
from app.create_token import create_token, issue_token
from app.db.session import session_scope
from app.runtime import run

CREDENTIALS = {"username": "student", "password": "TestPass2026!"}


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def login(client):
    response = client.post("/api/v1/auth/token", data=CREDENTIALS)
    assert response.status_code == 200
    return response.json()["access_token"]


def test_only_token_digests_are_stored_and_logout_revokes_all(client, accounts, db):
    pairs = [client.post("/api/v1/auth/token", data=CREDENTIALS).json() for _ in range(2)]
    access_tokens = {pair["access_token"] for pair in pairs}
    refresh_tokens = {pair["refresh_token"] for pair in pairs}
    tokens = access_tokens | refresh_tokens
    assert len(tokens) == 4
    rows = db.fetch_all("SELECT * FROM auth_sessions WHERE user_id = $1", (accounts["student"].id,))
    expected = {
        sha256(token.encode()).digest():
        datetime.fromtimestamp(jwt.decode(token, JWT_SECRET, algorithms=["HS256"])["exp"], timezone.utc)
        for token in tokens
    }
    assert len(rows) == 4
    assert {row["token_hash"]: row["expires_at"] for row in rows} == expected
    assert all(set(row) == {"token_hash", "user_id", "expires_at", "token_type", "session_id"} for row in rows)

    assert client.delete("/api/v2/auth/session", headers=bearer(pairs[0]["access_token"])).status_code == 200
    assert db.fetch_all("SELECT * FROM auth_sessions") == []
    for token in refresh_tokens:
        assert client.post("/api/v2/auth/refresh", json={"refresh_token": token}).status_code == 401
    for token in access_tokens:
        assert client.get("/api/v1/users/me", headers=bearer(token)).status_code == 401


def test_signed_token_without_session_is_rejected(client, accounts):
    token = create_token(accounts["student"])
    assert client.get("/api/v1/users/me", headers=bearer(token)).status_code == 401


@pytest.mark.parametrize("expired_source", ["jwt", "database"])
def test_expired_session_cannot_access_or_refresh(client, accounts, db, expired_source):
    if expired_source == "jwt":
        async def issue_expired():
            async with session_scope() as connection:
                return await issue_token(
                    connection, accounts["student"], now=datetime.now(timezone.utc) - timedelta(days=1)
                )

        token = run(issue_expired())
        db.execute("UPDATE auth_sessions SET expires_at = now() + interval '1 minute'")
    else:
        token = login(client)
        db.execute("UPDATE auth_sessions SET expires_at = now() - interval '1 second'")
    assert db.fetch_one("SELECT token_hash FROM auth_sessions WHERE token_type = 'access'")["token_hash"] == sha256(token.encode()).digest()
    assert client.get("/api/v1/users/me", headers=bearer(token)).status_code == 401
    assert client.post("/api/v2/auth/refresh", headers=bearer(token)).status_code == 401


def test_concurrent_refresh_creates_one_replacement(client, accounts, db):
    token = login(client)
    parallel_token = login(client)
    barrier = Barrier(2, timeout=5)

    def refresh(version):
        barrier.wait()
        return client.post(f"/api/{version}/auth/refresh", headers=bearer(token))

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(refresh, ("v1", "v2")))
    assert sorted(response.status_code for response in responses) == [200, 401]
    replacement = next(response.json()["access_token"] for response in responses if response.status_code == 200)
    assert db.fetch_all("SELECT token_hash FROM auth_sessions") == [
        {"token_hash": sha256(replacement.encode()).digest()}
    ]
    assert client.get("/api/v1/users/me", headers=bearer(replacement)).status_code == 200
    assert client.get("/api/v1/users/me", headers=bearer(token)).status_code == 401
    assert client.get("/api/v1/users/me", headers=bearer(parallel_token)).status_code == 401
