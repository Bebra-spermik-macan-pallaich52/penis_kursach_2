import asyncio
from datetime import datetime, time, timezone

from fastapi import HTTPException
from sqlalchemy import func
from sqlmodel import select

from app.models.journal_event import JournalEvent
from app.reports import make_report


def journal_filters(actor_id, action, start, end):
    if start and end and start > end:
        raise HTTPException(422, "Дата начала должна быть не позже даты окончания")
    conditions = []
    if actor_id is not None:
        conditions.append(JournalEvent.actor_id == actor_id)
    if action:
        conditions.append(JournalEvent.action == action)
    if start:
        conditions.append(JournalEvent.created_at >= datetime.combine(start, time.min, timezone.utc))
    if end:
        conditions.append(JournalEvent.created_at <= datetime.combine(end, time.max, timezone.utc))
    return conditions


def ordered_events(conditions):
    return select(JournalEvent).where(*conditions).order_by(
        JournalEvent.created_at.desc(), JournalEvent.id.desc(),
    )


async def list_events(db, conditions, page, page_size):
    total = await db.scalar(select(func.count()).select_from(JournalEvent).where(*conditions))
    offset = (page - 1) * page_size
    items = []
    if offset < total:
        items = (await db.scalars(ordered_events(conditions).limit(page_size).offset(offset))).all()
    return {"items": items, "total": total, "page": page, "page_size": page_size}


async def export_events(db, conditions):
    events = (await db.scalars(ordered_events(conditions).limit(10001))).all()
    if len(events) > 10000:
        raise HTTPException(422, "Сузьте период: один отчёт содержит до 10 000 событий")
    rows = [
        [event.id, event.created_at.isoformat(), event.actor_id or "—", event.action, event.entity, event.entity_id]
        for event in events
    ]
    return await asyncio.to_thread(
        make_report, "Журнал действий", ["ID", "Дата и время (UTC)", "Пользователь", "Действие", "Объект", "ID объекта"],
        rows, "xlsx", "journal",
    )
