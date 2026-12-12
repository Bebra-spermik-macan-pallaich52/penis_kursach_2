from datetime import date
from http import HTTPStatus
from io import BytesIO

from openpyxl import load_workbook
import pytest


@pytest.mark.parametrize("role,expected", [("student", HTTPStatus.FORBIDDEN), ("teacher", HTTPStatus.FORBIDDEN)])
def test_reporting_is_restricted(api_client, role_headers, role, expected):
    assert api_client.get("/api/v2/journal", headers=role_headers[role]).status_code == expected
    result = api_client.get("/api/v2/reports/statistics", params={"year": date.today().year}, headers=role_headers[role])
    assert result.status_code == expected


def test_year_report_agrees_with_workbook(api_client, role_headers):
    params = {"year": date.today().year}
    headers = role_headers["admin"]
    response = api_client.get("/api/v2/reports/statistics", params=params, headers=headers)
    assert response.status_code == HTTPStatus.OK
    data = response.json()
    assert data["draft"] + data["prepared"] + data["published"] == data["olympiads"]
    assert data["students"] <= data["enrollments"]

    response = api_client.get("/api/v2/reports/statistics/export", params=params, headers=headers)
    assert response.status_code == HTTPStatus.OK
    rows = dict(load_workbook(BytesIO(response.content)).active.values)
    assert rows["Олимпиады"] == data["olympiads"]
    assert rows["Уникальные студенты"] == data["students"]
