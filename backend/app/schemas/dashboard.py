"""Dashboard analytics Pydantic schemas."""

from typing import List

from pydantic import BaseModel

from app.schemas.notice import NoticeAdminResponse


class CategoryNoticeCount(BaseModel):
    """Notice count grouped by category."""

    category_id: str
    category_name: str
    category_slug: str
    total_count: int
    published_count: int


class DashboardSummaryResponse(BaseModel):
    """Administrator dashboard overview metrics and recent notices."""

    total_notices: int
    published_notices: int
    scheduled_notices: int = 0
    draft_notices: int
    archived_notices: int
    pinned_notices: int
    expired_notices: int
    total_media_files: int
    recent_notices: List[NoticeAdminResponse]
    category_breakdown: List[CategoryNoticeCount]
