from pathlib import Path
import os
import sys

import asyncpg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.database import connect, test_database_name
from app.runtime import run


async def main():
    url = os.environ["TEST_DATABASE_URL"]
    name = test_database_name(url)
    async with connect(url, transactional=False, database="postgres") as db:
        if not await db.fetch_one("SELECT 1 FROM pg_database WHERE datname = $1", name):
            identifier = '"' + name.replace('"', '""') + '"'
            try:
                await db.execute("CREATE DATABASE " + identifier)
            except asyncpg.InsufficientPrivilegeError as error:
                raise RuntimeError(
                    "Создайте тестовую БД по scripts/setup_database.sql от администратора"
                ) from error
            except asyncpg.DuplicateDatabaseError:
                print("Тестовая БД уже существует")
            else:
                print("Создана тестовая БД", name)
        else:
            print("Тестовая БД уже существует")
    async with connect(url) as db:
        await db.fetch_one("SELECT 1")
    print("Подключение к тестовой БД проверено")


if __name__ == "__main__":
    run(main())
