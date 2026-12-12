from datetime import date

from sqlalchemy import CheckConstraint, Text
from sqlmodel import Field, SQLModel


class Olympiad(SQLModel, table=True):
    __tablename__ = "olympiads"
    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="dates_order"),
        CheckConstraint("protocol_status IN ('draft', 'prepared', 'published')", name="valid_status"),
    )

    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(max_length=200)
    description: str = Field(default="", sa_type=Text)
    teacher_id: int = Field(foreign_key="users.id")
    start_date: date
    end_date: date
    protocol_status: str = Field(default="draft", max_length=20)
