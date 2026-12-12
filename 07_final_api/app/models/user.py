from datetime import date

from sqlalchemy import CheckConstraint
from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'teacher', 'student')", name="valid_role"),
        CheckConstraint("course BETWEEN 1 AND 6", name="valid_course"),
    )

    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(max_length=50, unique=True)
    password_hash: str = Field(max_length=256)
    full_name: str = Field(max_length=150)
    email: str = Field(max_length=254, unique=True)
    role: str = Field(max_length=20)
    birth_date: date | None = None
    institution: str = Field(default="", max_length=200)
    education_level: str = Field(default="", max_length=100)
    course: int | None = None
    specialty: str = Field(default="", max_length=150)
    is_active: bool = True
    token_version: int = 0
    created_by: int | None = Field(default=None, foreign_key="users.id")
