from datetime import datetime

from app.schemas.api_model import ApiModel


class JournalEventRead(ApiModel):
    id: int
    actor_id: int | None
    action: str
    entity: str
    entity_id: int
    created_at: datetime


class JournalPage(ApiModel):
    items: list[JournalEventRead]
    total: int
    page: int
    page_size: int
