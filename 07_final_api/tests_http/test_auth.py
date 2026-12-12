from http import HTTPStatus

import pytest


@pytest.mark.parametrize(
    "credentials,expected",
    [
        ({"username": "student2", "password": "WrongPassword2026!"}, HTTPStatus.UNAUTHORIZED),
        ({"username": "student2"}, HTTPStatus.UNPROCESSABLE_ENTITY),
    ],
)
def test_invalid_login(api_client, credentials, expected):
    response = api_client.post("/api/v2/auth/login", data=credentials)
    assert response.status_code == expected
    assert "detail" in response.json()


def test_pair_refresh_and_logout_over_http(api_client):
    login = api_client.post("/api/v2/auth/login", data={"username": "student2", "password": "Student2026!"})
    assert login.status_code == HTTPStatus.OK
    pair = login.json()
    refreshed = api_client.post("/api/v1/auth/refresh", json={"refresh_token": pair["refresh_token"]})
    assert refreshed.status_code == HTTPStatus.OK
    result = refreshed.json()
    assert result["refresh_token"] == pair["refresh_token"]
    assert result["access_token"] != pair["access_token"]
    headers = {"Authorization": "Bearer " + result["access_token"]}
    assert api_client.get("/api/v2/users/me", headers=headers).status_code == HTTPStatus.OK
    assert api_client.delete("/api/v2/auth/session", headers=headers).status_code == HTTPStatus.OK
    assert api_client.get("/api/v2/users/me", headers=headers).status_code == HTTPStatus.UNAUTHORIZED
    assert api_client.post("/api/v2/auth/refresh", json={"refresh_token": pair["refresh_token"]}).status_code == HTTPStatus.UNAUTHORIZED
