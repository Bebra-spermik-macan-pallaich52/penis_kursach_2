from contextlib import asynccontextmanager
from urllib.parse import parse_qs, unquote, urlsplit

import asyncpg

from app.config import DATABASE_URL


def postgres_url(url):
    # Accept DSNs written for earlier editions of the project.
    return url.replace("postgresql+asyncpg://", "postgresql://", 1).replace(
        "postgresql+psycopg://", "postgresql://", 1
    )


def test_database_name(url):
    parsed = urlsplit(postgres_url(url))
    name = unquote(parsed.path.removeprefix("/"))
    if not name.endswith("_test") or {"database", "dbname"} & parse_qs(parsed.query).keys():
        raise ValueError("Укажите отдельную тестовую БД с суффиксом _test в пути URL")
    return name


class Database:
    """One asyncpg connection with explicit transaction boundaries."""

    def __init__(self, connection, transactional):
        self.connection = connection
        self.transactional = transactional
        self.transaction = None

    async def _begin(self):
        if self.transactional and self.transaction is None:
            transaction = self.connection.transaction()
            await transaction.start()
            self.transaction = transaction

    async def execute(self, query, *values):
        await self._begin()
        return await self.connection.execute(query, *values)

    async def fetch_one(self, query, *values):
        await self._begin()
        row = await self.connection.fetchrow(query, *values)
        return dict(row) if row is not None else None

    async def fetch_all(self, query, *values):
        await self._begin()
        return [dict(row) for row in await self.connection.fetch(query, *values)]

    async def commit(self):
        if self.transaction is not None:
            transaction, self.transaction = self.transaction, None
            await transaction.commit()

    async def rollback(self):
        if self.transaction is not None:
            transaction, self.transaction = self.transaction, None
            await transaction.rollback()


@asynccontextmanager
async def connect(url=None, *, transactional=True, **options):
    url = postgres_url(url or DATABASE_URL)
    if not url.startswith(("postgresql://", "postgres://")):
        raise ValueError("Укажите адрес PostgreSQL в .env")
    try:
        connection = await asyncpg.connect(url, **options)
    except (OSError, TimeoutError) as error:
        raise asyncpg.PostgresConnectionError("Не удалось подключиться к PostgreSQL") from error
    db = Database(connection, transactional)
    try:
        try:
            yield db
        except BaseException:
            await db.rollback()
            raise
        else:
            await db.commit()
    finally:
        await connection.close()


async def get_db():
    async with connect() as db:
        yield db


async def execute(db, query, values=()):
    return await db.execute(query, *values)


async def fetch_one(db, query, values=()):
    return await db.fetch_one(query, *values)


async def fetch_all(db, query, values=()):
    return await db.fetch_all(query, *values)
