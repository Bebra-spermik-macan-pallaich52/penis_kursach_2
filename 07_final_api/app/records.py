from app.names import read_full_name


async def insert_user(db, user):
    user.full_name = read_full_name(user.full_name)
    return await insert_record(db, user)


async def insert_record(db, item):
    db.add(item)
    await db.flush()
    return item


def update_fields(item, values):
    if "full_name" in values:
        values = {**values, "full_name": read_full_name(values["full_name"])}
    item.sqlmodel_update(values)
