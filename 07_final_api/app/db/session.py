from contextlib import asynccontextmanager
from functools import lru_cache

import asyncpg
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import DATABASE_URL
from app.database import postgres_url


@lru_cache
def session_factory():
    dsn = postgres_url(DATABASE_URL)
    url = make_url(dsn).set(drivername="postgresql+asyncpg")

    async def open_connection():
        try:
            return await asyncpg.connect(dsn)
        except (OSError, TimeoutError) as error:
            raise asyncpg.PostgresConnectionError("Не удалось подключиться к PostgreSQL") from error

    engine = create_async_engine(url, poolclass=NullPool, hide_parameters=True, async_creator=open_connection)
    return async_sessionmaker(engine, expire_on_commit=False)


@asynccontextmanager
async def session_scope():
    async with session_factory()() as session:
        try:
            yield session
            await session.commit()
        except BaseException:
            await session.rollback()
            raise


async def get_db():
    async with session_scope() as session:
        yield session
