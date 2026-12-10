"""Revoked JWT token ORM model for server-side logout."""

from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class RevokedToken(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Stores revoked JWT token identifiers (JTI) until their expiration."""

    __tablename__ = "revoked_tokens"

    jti: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    def __repr__(self) -> str:
        return f"<RevokedToken(jti={self.jti})>"
