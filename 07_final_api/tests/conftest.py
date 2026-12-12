from datetime import date
import os
from pathlib import Path
import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
test_url = os.environ["TEST_DATABASE_URL"]
os.environ["DATABASE_URL"] = test_url

from app.runtime import run
from app.main import app
from app.database import connect, test_database_name as database_name
from app.migrate import migrate
from app.db.session import session_scope
from app.models.user import User
from app.models.olympiad import Olympiad
from app.records import insert_user, insert_record
from app.security import hash_password
from app.create_token import issue_token
from app.rate_limit import limiter


@pytest.fixture(scope="session", autouse=True)
def test_database():
    expected = database_name(test_url)

    async def verify_and_migrate():
        async with connect() as connection:
            actual = await connection.fetch_one("SELECT current_database() AS name")
            if actual["name"] != expected:
                raise RuntimeError("Подключение не ведёт в ожидаемую тестовую БД")
        await migrate()

    run(verify_and_migrate())


class TestDatabase:
    # Each call uses a connection on its own event loop, independent of TestClient.
    def _query(self, method, query, values):
        async def execute_query():
            async with connect() as connection:
                return await getattr(connection, method)(query, *values)

        return run(execute_query())

    def execute(self, query, values=()):
        return self._query("execute", query, values)

    def fetch_one(self, query, values=()):
        return self._query("fetch_one", query, values)

    def fetch_all(self, query, values=()):
        return self._query("fetch_all", query, values)


@pytest.fixture(autouse=True)
def reset_rate_limits():
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture
def db(test_database):
    connection = TestDatabase()
    truncate = (
        "TRUNCATE journal_events, auth_sessions, attachments, participations, olympiads, users RESTART IDENTITY"
    )
    connection.execute(truncate)
    try:
        yield connection
    finally:
        connection.execute(truncate)


@pytest.fixture
def client(db, tmp_path, monkeypatch):
    import app.api.controllers.attachments as files
    monkeypatch.setattr(files, "STORAGE", tmp_path)
    with TestClient(app) as api:
        yield api


@pytest.fixture(scope="session")
def password_hash():
    return hash_password("TestPass2026!")


@pytest.fixture
def accounts(db, password_hash):
    async def create():
        users = {}
        async with session_scope() as connection:
            for role, username in [("admin", "admin"), ("teacher", "teacher"),
                                    ("teacher", "other_teacher"), ("student", "student"),
                                    ("student", "other_student")]:
                item = User(username=username, password_hash=password_hash, role=role,
                            full_name=username + " Тестовый Пользователь", email=username + "@example.org",
                            birth_date=date(2006, 1, 1), institution="Колледж", education_level="СПО",
                            course=3, specialty="Информационные системы")
                await insert_user(connection, item)
                users[username] = item
        return users
    return run(create())


@pytest.fixture
def headers(accounts):
    async def create_headers():
        async with session_scope() as connection:
            return {
                name: {"Authorization": "Bearer " + await issue_token(connection, user)}
                for name, user in accounts.items()
            }

    return run(create_headers())


@pytest.fixture
def olympiad(db, accounts):
    async def create():
        item = Olympiad(title="Олимпиада Python", description="Учебная олимпиада",
                        teacher_id=accounts["teacher"].id, start_date=date.today(), end_date=date.today())
        async with session_scope() as connection:
            await insert_record(connection, item)
        return item
    return run(create())
