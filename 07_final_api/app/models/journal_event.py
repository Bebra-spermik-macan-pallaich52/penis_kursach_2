from datetime import datetime, timezone

from sqlalchemy import DateTime, Index
from sqlmodel import Field, SQLModel


class JournalEvent(SQLModel, table=True):
    __tablename__ = "journal_events"
    __table_args__ = (Index("journal_events_created_idx", "created_at", "id"),)

    id: int | None = Field(default=None, primary_key=True)
    actor_id: int | None = Field(default=None, foreign_key="users.id", ondelete="SET NULL")
    action: str = Field(max_length=40)
    entity: str = Field(max_length=24)
    entity_id: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), sa_type=DateTime(timezone=True))
