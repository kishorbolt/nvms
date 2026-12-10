"""Notice category ORM model."""

from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.notice import Notice


class NoticeCategory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Normalized categories for school notices."""

    __tablename__ = "notice_categories"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    notices: Mapped[List["Notice"]] = relationship("Notice", back_populates="category")

    def __repr__(self) -> str:
        return f"<NoticeCategory(slug={self.slug}, name={self.name})>"
