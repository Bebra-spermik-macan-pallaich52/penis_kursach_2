from app.errors import log_error
from app.database import fetch_one
from app.database import execute
from app.names import read_full_name


async def insert_user(db, user):
    try:
        user.full_name = read_full_name(user.full_name)
        row = await fetch_one(
            db,
            """
                INSERT INTO users (username, password_hash, full_name, email, role, birth_date,
                    institution, education_level, course, specialty, is_active, token_version, created_by)
                VALUES ($1, $2, $3, $4, $5,
                    $6, $7, $8, $9, $10,
                    $11, $12, $13) RETURNING id
            """,
            (
                user.username, user.password_hash, user.full_name,
                user.email, user.role, user.birth_date,
                user.institution, user.education_level, user.course,
                user.specialty, user.is_active, user.token_version,
                user.created_by,
            ),
        )
        user.id = row["id"]
        return user
    except Exception as error:
        log_error(error, "insert_user")
        raise


async def insert_olympiad(db, item):
    try:
        row = await fetch_one(
            db,
            """
                INSERT INTO olympiads (title, description, teacher_id, start_date, end_date, protocol_status)
                VALUES ($1, $2, $3, $4, $5,
                    $6) RETURNING id
            """,
            (
                item.title, item.description, item.teacher_id,
                item.start_date, item.end_date, item.protocol_status,
            ),
        )
        item.id = row["id"]
        return item
    except Exception as error:
        log_error(error, "insert_olympiad")
        raise


async def insert_participation(db, item):
    try:
        row = await fetch_one(
            db,
            """
                INSERT INTO participations (olympiad_id, student_id, score, result)
                VALUES ($1, $2, $3, $4) RETURNING id
            """,
            (
                item.olympiad_id, item.student_id, item.score,
                item.result,
            ),
        )
        item.id = row["id"]
        return item
    except Exception as error:
        log_error(error, "insert_participation")
        raise


async def insert_attachment(db, item):
    try:
        row = await fetch_one(
            db,
            """
                INSERT INTO attachments (olympiad_id, kind, title, original_name, stored_name)
                VALUES ($1, $2, $3, $4, $5)
                RETURNING id
            """,
            (
                item.olympiad_id, item.kind, item.title,
                item.original_name, item.stored_name,
            ),
        )
        item.id = row["id"]
        return item
    except Exception as error:
        log_error(error, "insert_attachment")
        raise


async def update_fields(db, table, record_id, values):
    try:
        fields = {
            "users": {
                "full_name",
                "email",
                "birth_date",
                "institution",
                "education_level",
                "course",
                "specialty",
                "password_hash",
                "is_active",
            },
            "olympiads": {
                "title",
                "description",
                "teacher_id",
                "start_date",
                "end_date",
                "protocol_status",
            },
            "participations": {"score", "result"},
            "attachments": {"kind", "title", "original_name", "stored_name"},
        }
        if table not in fields or set(values) - fields[table]:
            raise ValueError("Неизвестные поля таблицы")
        if table == "users" and "full_name" in values:
            values["full_name"] = read_full_name(values["full_name"])
        if values:
            columns = ", ".join(f'"{name}" = ${index}' for index, name in enumerate(values, 1))
            query = f'UPDATE "{table}" SET {columns} WHERE id = ${len(values) + 1}'
            await execute(db, query, [*values.values(), record_id])
    except Exception as error:
        log_error(error, "update_fields")
        raise
