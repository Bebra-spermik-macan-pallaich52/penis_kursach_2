from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.controllers import olympiads as controller
from app.db.session import get_db
from app.rate_limit import RateLimitedRoute
from app.schemas.olympiad_page import OlympiadPage

router = APIRouter(route_class=RateLimitedRoute, tags=["Олимпиады v2"])


@router.get(
    "/olympiads", response_model=OlympiadPage, summary="Олимпиады: поиск, год, пагинация"
)
async def list_olympiads_v2(
    year: int | None = Query(default=None, ge=2000, le=2100),
    search: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, alias="pageSize", ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    return await controller.list_olympiads_v2(year, search, page, page_size, db)
