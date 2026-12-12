"""HTTP scenarios for a running Uvicorn instance on a dedicated test database."""

import os
from urllib.parse import urlsplit

import httpx
import pytest


@pytest.fixture(scope="session")
def api_client():
    url = os.getenv("TEST_HTTP_BASE_URL", "")
    target = urlsplit(url)
    if target.scheme != "http" or target.hostname not in {"127.0.0.1", "localhost", "::1"}:
        pytest.fail("Укажите loopback-адрес учебного сервера в TEST_HTTP_BASE_URL")
    with httpx.Client(base_url=url.rstrip("/"), timeout=15, trust_env=False) as client:
        response = client.get("/health")
        assert response.status_code == 200 and response.json()["database"] == "postgresql"
        yield client


@pytest.fixture(scope="session")
def role_headers(api_client):
    credentials = {
        "admin": ("admin", "Admin2026!"),
        "teacher": ("teacher1", "Teacher2026!"),
        "student": ("student1", "Student2026!"),
    }
    headers = {}
    for role, (username, password) in credentials.items():
        response = api_client.post("/api/v2/auth/login", data={"username": username, "password": password})
        assert response.status_code == 200
        headers[role] = {"Authorization": "Bearer " + response.json()["access_token"]}
    return headers
