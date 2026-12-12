from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.controllers import journal
from app.db.session import get_db
from app.models.user import User
from app.rate_limit import RateLimitedRoute
from app.schemas.journal import JournalPage
from app.security import require_admin

router = APIRouter(route_class=RateLimitedRoute, tags=["Журнал действий"])


def filters(
    actor_id: Annotated[int | None, Query(alias="actorId", ge=1, le=2**31 - 1)] = None,
    action: Annotated[str | None, Query(min_length=1, max_length=40)] = None,
    start: Annotated[date | None, Query(alias="dateFrom")] = None,
    end: Annotated[date | None, Query(alias="dateTo")] = None,
):
    return journal.journal_filters(actor_id, action, start, end)


@router.get("/journal", response_model=JournalPage, summary="Журнал действий с фильтрами")
async def list_events(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 20,
    conditions=Depends(filters),
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    return await journal.list_events(db, conditions, page, page_size)


@router.get(
    "/reports/journal", response_class=Response, summary="Скачать журнал действий в Excel",
    responses={200: {"content": {
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {
            "schema": {"type": "string", "format": "binary"}
        }
    }}},
)
async def export_events(
    conditions=Depends(filters), user: User = Depends(require_admin), db: AsyncSession = Depends(get_db),
):
    return await journal.export_events(db, conditions)
