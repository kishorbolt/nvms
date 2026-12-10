"""Media asset metadata ORM model."""

import enum
from typing import Optional
import uuid

from sqlalchemy import BigInteger, Enum, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class MediaType(str, enum.Enum):
    """Supported uploaded media asset types."""

    IMAGE = "IMAGE"
    PDF = "PDF"


class Media(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Metadata and storage reference for uploaded images and PDF circulars."""

    __tablename__ = "media"

    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    media_type: Mapped[MediaType] = mapped_column(
        Enum(MediaType, name="media_type_enum"),
        nullable=False,
        index=True,
    )
    storage_provider: Mapped[str] = mapped_column(String(50), default="local", nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    public_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    uploaded_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admins.id", ondelete="SET NULL"),
        nullable=True,
    )

    uploaded_by = relationship("Admin", foreign_keys=[uploaded_by_id])

    def __repr__(self) -> str:
        return f"<Media(id={self.id}, type={self.media_type}, key={self.storage_key})>"
