from docx import Document
from app import init_db
from app.db.session import session_scope
from app.runtime import run
from app.security import verify_password


def test_demo_records_and_repeat(db, tmp_path, monkeypatch):
    """Учебные данные и документы созданы в нужном количестве и не дублируются."""
    monkeypatch.setattr(init_db, "STORAGE", tmp_path)
    async def fill():
        async with session_scope() as connection:
            await init_db.seed_demo(connection)
    run(fill())
    tables = ("users", "olympiads", "participations", "attachments")
    expected = [111, 50, 150, 200]
    assert [db.fetch_one("SELECT count(*) AS total FROM " + table)["total"] for table in tables] == expected
    assert db.fetch_one("SELECT count(*) AS total FROM users WHERE role = 'teacher'")["total"] == 50
    assert db.fetch_one("SELECT count(*) AS total FROM users WHERE role = 'student'")["total"] == 60
    admin = db.fetch_one("SELECT * FROM users WHERE username = 'admin'")
    assert verify_password("Admin2026!", admin["password_hash"])
    assert {row["kind"] for row in db.fetch_all("SELECT kind FROM attachments")} == {
        "regulation", "task", "certificate", "award"}
    names = {row["stored_name"] for row in db.fetch_all("SELECT stored_name FROM attachments")}
    assert len(names) == 200
    for name in names:
        assert Document(tmp_path / name).paragraphs[0].text
    run(fill())
    assert [db.fetch_one("SELECT count(*) AS total FROM " + table)["total"] for table in tables] == expected
    assert {path.name for path in tmp_path.iterdir()} == names
