"""Notice ORM model."""

from datetime import datetime
import enum
from typing import Optional
import uuid

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class NoticeStatus(str, enum.Enum):
    """Lifecycle states of a school notice."""

    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    EXPIRED = "EXPIRED"
    ARCHIVED = "ARCHIVED"


class Notice(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Digital Notice Board announcement with optional image, PDF, and video URL."""

    __tablename__ = "notices"
    __table_args__ = (
        Index("ix_notices_public_listing", "status", "is_pinned", "published_at"),
        Index("ix_notices_status_expires", "status", "expires_at"),
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(280), unique=True, index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notice_categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    featured_image_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("media.id", ondelete="SET NULL"),
        nullable=True,
    )
    pdf_attachment_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("media.id", ondelete="SET NULL"),
        nullable=True,
    )
    video_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    visibility_duration_days: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    status: Mapped[NoticeStatus] = mapped_column(
        Enum(NoticeStatus, name="notice_status_enum"),
        default=NoticeStatus.DRAFT,
        nullable=False,
        index=True,
    )
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admins.id", ondelete="SET NULL"),
        nullable=True,
    )
    updated_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admins.id", ondelete="SET NULL"),
        nullable=True,
    )

    category = relationship("NoticeCategory", back_populates="notices")
    featured_image = relationship("Media", foreign_keys=[featured_image_id])
    pdf_attachment = relationship("Media", foreign_keys=[pdf_attachment_id])
    created_by = relationship("Admin", foreign_keys=[created_by_id])
    updated_by = relationship("Admin", foreign_keys=[updated_by_id])

    def __repr__(self) -> str:
        return f"<Notice(id={self.id}, title={self.title!r}, status={self.status})>"
