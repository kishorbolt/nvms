"""Aggregate exports for all SQLAlchemy ORM models."""

from app.models.admin import Admin
from app.models.gallery import Gallery
from app.models.media import Media, MediaType
from app.models.notice import Notice, NoticeStatus
from app.models.notice_category import NoticeCategory
from app.models.revoked_token import RevokedToken
from app.models.school_profile import SchoolProfile

__all__ = [
    "Admin",
    "Gallery",
    "Media",
    "MediaType",
    "Notice",
    "NoticeCategory",
    "NoticeStatus",
    "RevokedToken",
    "SchoolProfile",
]
