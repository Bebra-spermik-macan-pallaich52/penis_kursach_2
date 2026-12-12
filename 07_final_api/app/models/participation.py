from decimal import Decimal

from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlmodel import Field, SQLModel


class Participation(SQLModel, table=True):
    __tablename__ = "participations"
    __table_args__ = (
        UniqueConstraint("olympiad_id", "student_id", name="unique_enrollment"),
        CheckConstraint("score >= 0", name="nonnegative_score"),
        CheckConstraint("score <= 999999.99", name="maximum_score"),
        CheckConstraint("result IN ('winner', 'prize', 'participant')", name="valid_result"),
    )

    id: int | None = Field(default=None, primary_key=True)
    olympiad_id: int = Field(foreign_key="olympiads.id")
    student_id: int = Field(foreign_key="users.id")
    score: Decimal | None = Field(default=None, max_digits=8, decimal_places=2)
    result: str | None = Field(default=None, max_length=20)
