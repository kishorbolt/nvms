"""Dashboard statistics aggregation service."""

from sqlalchemy.orm import Session

from app.repositories.media_repository import MediaRepository
from app.repositories.notice_repository import NoticeRepository
from app.schemas.dashboard import CategoryNoticeCount, DashboardSummaryResponse
from app.schemas.notice import NoticeAdminResponse


class DashboardService:
    """Computes administrator dashboard metrics and recent notice activity."""

    def __init__(self, db: Session) -> None:
        self.notice_repo = NoticeRepository(db)
        self.media_repo = MediaRepository(db)

    def get_summary(self, recent_limit: int = 5) -> DashboardSummaryResponse:
        counts = self.notice_repo.get_dashboard_counts()
        recent = self.notice_repo.list_recent_admin(limit=recent_limit)
        breakdown = self.notice_repo.get_category_breakdown()
        total_media = self.media_repo.count_all()

        return DashboardSummaryResponse(
            **counts,
            total_media_files=total_media,
            recent_notices=[NoticeAdminResponse.model_validate(item) for item in recent],
            category_breakdown=[CategoryNoticeCount(**row) for row in breakdown],
        )
