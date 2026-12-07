import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.mark.parametrize(
    "method,path,quota,initial_status",
    [
        ("POST", "/auth/token", 10, 422),
        ("POST", "/auth/refresh", 30, 401),
        ("DELETE", "/auth/session", 30, 401),
        ("GET", "/reports/annual?year=2026", 15, 401),
        ("POST", "/olympiads/42/attachments", 20, 401),
    ],
)
def test_limit_counts_rejected_requests_across_versions(client, method, path, quota, initial_status):
    for index in range(quota):
        version = "v1" if index % 2 == 0 else "v2"
        response = client.request(method, f"/api/{version}{path}")
        assert response.status_code == initial_status
    blocked = client.request(method, f"/api/v2{path}")
    assert blocked.status_code == 429
    assert blocked.json() == {"detail": "Слишком много запросов. Повторите попытку позже."}
    assert 0 < int(blocked.headers["Retry-After"]) <= 60
    assert client.get("/api/v1/olympiads").status_code == 200

    with TestClient(app, client=("198.51.100.12", 50000)) as other_client:
        assert other_client.request(method, f"/api/v1{path}").status_code == initial_status


def test_general_limit_uses_one_budget_for_api_versions(client):
    for _ in range(120):
        assert client.get("/api/v1/olympiads").status_code == 200
    assert client.get("/api/v2/olympiads").status_code == 429
    assert client.get("/health").status_code == 200
