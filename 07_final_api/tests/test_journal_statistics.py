from datetime import date
from io import BytesIO

from openpyxl import load_workbook


def test_journal_filters_permissions_and_export(client, accounts, headers):
    assert client.get("/api/v2/journal", headers=headers["teacher"]).status_code == 403
    response = client.post("/api/v2/auth/login", data={"username": "student", "password": "TestPass2026!"})
    assert response.status_code == 200

    admin = headers["admin"]
    student_id = accounts["student"].id
    params = {"actorId": student_id, "action": "login", "pageSize": 1}
    response = client.get("/api/v2/journal", params=params, headers=admin)
    assert response.status_code == 200
    page = response.json()
    assert page["total"] == 1
    event, = page["items"]
    assert (event["actorId"], event["entity"], event["entityId"]) == (student_id, "user", student_id)
    assert set(event) == {"actorId", "entity", "entityId", "id", "action", "createdAt"}
    assert client.get("/api/v2/journal", params={"dateFrom": "2026-02-01", "dateTo": "2026-01-01"}, headers=admin).status_code == 422

    export = client.get("/api/v2/reports/journal", params={"actorId": student_id}, headers=admin)
    assert export.status_code == 200
    rows = list(load_workbook(BytesIO(export.content)).active.values)
    assert rows[-1][2:] == (student_id, "login", "user", student_id)


def test_statistics_counts_results_after_publication(client, olympiad, headers):
    params = {"year": date.today().year}
    route = "/api/v2/reports/statistics"
    assert client.get(route, params=params, headers=headers["teacher"]).status_code == 403
    path = f"/api/v2/olympiads/{olympiad.id}"
    enrollment = client.post(path + "/participations", headers=headers["student"])
    assert enrollment.status_code == 201
    result = client.put(
        f"/api/v2/participations/{enrollment.json()['id']}/result",
        json={"score": 99, "result": "winner"}, headers=headers["teacher"],
    )
    assert result.status_code == 200
    admin = headers["admin"]
    draft = client.get(route, params=params, headers=admin).json()
    assert draft["draft"] == draft["enrollments"] == draft["students"] == 1
    assert draft["winners"] == 0
    assert client.patch(path + "/protocol", json={"status": "prepared"}, headers=headers["teacher"]).status_code == 200
    assert client.patch(path + "/protocol", json={"status": "published"}, headers=admin).status_code == 200
    summary = client.get(route, params=params, headers=admin)
    assert summary.status_code == 200
    assert summary.json()["winners"] == summary.json()["published"] == 1

    export = client.get(route + "/export", params=params, headers=admin)
    assert export.status_code == 200
    rows = dict(load_workbook(BytesIO(export.content)).active.values)
    assert rows["Победители"] == rows["Опубликованные протоколы"] == 1
