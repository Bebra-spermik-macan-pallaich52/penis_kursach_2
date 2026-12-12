from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.controllers import statistics
from app.db.session import get_db
from app.models.user import User
from app.rate_limit import RateLimitedRoute
from app.schemas.statistics import StatisticsRead
from app.security import require_admin

router = APIRouter(route_class=RateLimitedRoute, tags=["Статистика"])
Year = Annotated[int, Query(ge=2000, le=2100)]


@router.get("/reports/statistics", response_model=StatisticsRead, summary="Статистика олимпиад за год")
async def annual_statistics(
    year: Year, user: User = Depends(require_admin), db: AsyncSession = Depends(get_db),
):
    return await statistics.annual_statistics(db, year)


@router.get(
    "/reports/statistics/export", response_class=Response, summary="Скачать статистику в Excel",
    responses={200: {"content": {
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {
            "schema": {"type": "string", "format": "binary"}
        }
    }}},
)
async def export_statistics(
    year: Year, user: User = Depends(require_admin), db: AsyncSession = Depends(get_db),
):
    return await statistics.export_statistics(db, year)
