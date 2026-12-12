from datetime import date
from http import HTTPStatus
from io import BytesIO

from faker import Faker
from openpyxl import load_workbook
import pytest


@pytest.mark.parametrize(
    "params,expected",
    [
        ({"page": 1, "pageSize": 5}, HTTPStatus.OK),
        ({"page": 0}, HTTPStatus.UNPROCESSABLE_ENTITY),
        ({"pageSize": 101}, HTTPStatus.UNPROCESSABLE_ENTITY),
        ({"year": 1999}, HTTPStatus.UNPROCESSABLE_ENTITY),
    ],
)
def test_pagination_boundaries(api_client, params, expected):
    response = api_client.get("/api/v2/olympiads", params=params)
    assert response.status_code == expected
    if expected == HTTPStatus.OK:
        assert len(response.json()["items"]) <= params["pageSize"]
    else:
        assert "detail" in response.json()


def test_olympiad_workflow(api_client, role_headers):
    fake = Faker("ru_RU")
    title = f"Проверка API: {fake.lexify(text='????????')}"
    today = date.today().isoformat()
    teacher = api_client.get("/api/v2/users/me", headers=role_headers["teacher"]).json()
    payload = {"title": title, "teacherId": teacher["id"], "startDate": today, "endDate": today}
    assert api_client.post("/api/v2/olympiads", json=payload, headers=role_headers["student"]).status_code == HTTPStatus.FORBIDDEN
    created = api_client.post("/api/v2/olympiads", json=payload, headers=role_headers["admin"])
    assert created.status_code == HTTPStatus.CREATED
    item_id = created.json()["id"]
    path = f"/api/v2/olympiads/{item_id}"
    results = api_client.get("/api/v2/olympiads", params={"search": title}).json()
    assert [item["id"] for item in results["items"]] == [item_id]

    registration = api_client.post(path + "/participations", headers=role_headers["student"])
    assert registration.status_code == HTTPStatus.CREATED
    duplicate = api_client.post(path + "/participations", headers=role_headers["student"])
    assert duplicate.status_code == HTTPStatus.CONFLICT
    result = api_client.put(
        f"/api/v2/participations/{registration.json()['id']}/result",
        json={"score": 96, "result": "winner"}, headers=role_headers["teacher"],
    )
    assert result.status_code == HTTPStatus.OK
    assert api_client.get(path + "/protocol").status_code == HTTPStatus.NOT_FOUND
    assert api_client.patch(
        path + "/protocol", json={"status": "prepared"}, headers=role_headers["teacher"],
    ).status_code == HTTPStatus.OK
    assert api_client.patch(
        path + "/protocol", json={"status": "published"}, headers=role_headers["admin"],
    ).status_code == HTTPStatus.OK
    protocol = api_client.get(path + "/protocol")
    assert protocol.status_code == HTTPStatus.OK
    assert protocol.json()["participants"][0]["score"] == 96
    report = api_client.get(path + "/reports/protocol", params={"format": "xlsx"}, headers=role_headers["teacher"])
    assert report.status_code == HTTPStatus.OK
    workbook = load_workbook(BytesIO(report.content))
    assert any(96 in values for values in workbook.active.values)

    journal = api_client.get(
        "/api/v2/journal", params={"action": "protocol_published"}, headers=role_headers["admin"]
    )
    assert journal.status_code == HTTPStatus.OK
    assert any(event["entityId"] == item_id for event in journal.json()["items"])
