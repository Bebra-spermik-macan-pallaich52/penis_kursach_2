from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Index
from sqlmodel import Field, SQLModel


class AuthSession(SQLModel, table=True):
    __tablename__ = "auth_sessions"
    __table_args__ = (
        CheckConstraint("octet_length(token_hash) = 32", name="auth_sessions_token_hash_check"),
        CheckConstraint("token_type IN ('access', 'refresh')", name="valid_token_type"),
        CheckConstraint("token_type <> 'refresh' OR session_id IS NOT NULL", name="refresh_session_required"),
        Index("auth_sessions_user_expiry_idx", "user_id", "expires_at"),
        Index("auth_sessions_family_idx", "session_id", "token_type"),
    )

    token_hash: bytes = Field(primary_key=True)
    user_id: int = Field(foreign_key="users.id", ondelete="CASCADE")
    expires_at: datetime = Field(sa_type=DateTime(timezone=True))
    token_type: str = Field(default="access", max_length=7)
    session_id: UUID | None = None
