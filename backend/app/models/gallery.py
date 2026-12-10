"""Gallery ORM model for campus and event photographs."""

from typing import Optional
import uuid

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Gallery(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Photo gallery entry linked to an uploaded Media record."""

    __tablename__ = "gallery"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), default="Campus", nullable=False, index=True)
    media_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("media.id", ondelete="CASCADE"),
        nullable=False,
    )
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    uploaded_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admins.id", ondelete="SET NULL"),
        nullable=True,
    )

    media = relationship("Media", foreign_keys=[media_id])
    uploaded_by = relationship("Admin", foreign_keys=[uploaded_by_id])

    def __repr__(self) -> str:
        return f"<Gallery(id={self.id}, title={self.title!r}, category={self.category!r})>"
