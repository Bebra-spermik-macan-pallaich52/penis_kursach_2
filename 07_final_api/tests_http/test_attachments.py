from http import HTTPStatus

import pytest


@pytest.mark.parametrize(
    ("filename", "content", "expected"),
    [
        ("regulation.txt", b"Rules of the competition", HTTPStatus.CREATED),
        ("regulation.pdf", b"Invalid PDF", HTTPStatus.UNPROCESSABLE_ENTITY),
        ("regulation.exe", b"Unsupported extension", HTTPStatus.UNPROCESSABLE_ENTITY),
    ],
)
def test_upload_content_and_public_download(api_client, role_headers, filename, content, expected):
    teacher = role_headers["teacher"]
    profile = api_client.get("/api/v2/users/me", headers=teacher).json()
    olympiads = api_client.get("/api/v1/olympiads").json()
    owned = next(item for item in olympiads if item["teacherId"] == profile["id"])
    path = f"/api/v2/olympiads/{owned['id']}/attachments"
    response = api_client.post(
        path, data={"kind": "regulation", "title": "Проверка загрузки"},
        files={"file": (filename, content, "application/octet-stream")}, headers=teacher,
    )
    assert response.status_code == expected
    if expected == HTTPStatus.CREATED:
        attachment = f"/api/v2/attachments/{response.json()['id']}"
        try:
            downloaded = api_client.get(attachment)
            assert downloaded.status_code == HTTPStatus.OK
            assert downloaded.content == content
        finally:
            assert api_client.delete(attachment, headers=teacher).status_code == HTTPStatus.NO_CONTENT
    else:
        assert "detail" in response.json()
