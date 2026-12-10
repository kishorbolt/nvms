"""Aggregate exports for Pydantic schemas."""

from app.schemas.auth import (
    AdminLoginRequest,
    AdminPasswordChangeRequest,
    AdminProfileResponse,
    TokenResponse,
)
from app.schemas.category import NoticeCategoryPublicResponse, NoticeCategoryResponse
from app.schemas.common import MessageResponse, PaginatedResponse, PaginationMeta
from app.schemas.dashboard import CategoryNoticeCount, DashboardSummaryResponse
from app.schemas.media import MediaResponse
from app.schemas.notice import (
    NoticeAdminResponse,
    NoticeCreatePayload,
    NoticePublicResponse,
    NoticeUpdatePayload,
)
from app.schemas.portfolio import GalleryItemResponse, SchoolProfileResponse

__all__ = [
    "AdminLoginRequest",
    "AdminPasswordChangeRequest",
    "AdminProfileResponse",
    "CategoryNoticeCount",
    "DashboardSummaryResponse",
    "GalleryItemResponse",
    "MediaResponse",
    "MessageResponse",
    "NoticeAdminResponse",
    "NoticeCategoryPublicResponse",
    "NoticeCategoryResponse",
    "NoticeCreatePayload",
    "NoticePublicResponse",
    "NoticeUpdatePayload",
    "PaginatedResponse",
    "PaginationMeta",
    "SchoolProfileResponse",
    "TokenResponse",
]
