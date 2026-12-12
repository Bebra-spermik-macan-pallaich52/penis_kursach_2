from sqlalchemy import CheckConstraint
from sqlmodel import Field, SQLModel


class Attachment(SQLModel, table=True):
    __tablename__ = "attachments"
    __table_args__ = (
        CheckConstraint("kind IN ('regulation', 'task', 'certificate', 'award')", name="valid_kind"),
    )

    id: int | None = Field(default=None, primary_key=True)
    olympiad_id: int = Field(foreign_key="olympiads.id")
    kind: str = Field(default="", max_length=20)
    title: str = Field(default="", max_length=150)
    original_name: str = Field(default="", max_length=200)
    stored_name: str = Field(default="", max_length=100)
