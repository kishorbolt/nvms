"""Repository for NoticeCategory database operations."""

from typing import List, Optional, Tuple
import uuid

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.models.notice import Notice, NoticeStatus
from app.models.notice_category import NoticeCategory
from app.utils.datetime_utils import utc_now


class CategoryRepository:
    """Encapsulates queries for notice categories."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, category_id: uuid.UUID) -> Optional[NoticeCategory]:
        return self.db.get(NoticeCategory, category_id)

    def get_by_slug(self, slug: str) -> Optional[NoticeCategory]:
        stmt = select(NoticeCategory).where(NoticeCategory.slug == slug)
        return self.db.scalar(stmt)

    def list_all_active(self) -> List[NoticeCategory]:
        stmt = (
            select(NoticeCategory)
            .where(NoticeCategory.is_active.is_(True))
            .order_by(NoticeCategory.display_order.asc(), NoticeCategory.name.asc())
        )
        return list(self.db.scalars(stmt).all())

    def list_public_with_counts(self) -> List[Tuple[NoticeCategory, int]]:
        """Return active categories with counts of currently visible public notices."""
        now = utc_now()
        active_notice_condition = and_(
            Notice.category_id == NoticeCategory.id,
            Notice.status == NoticeStatus.PUBLISHED,
            or_(Notice.published_at.is_(None), Notice.published_at <= now),
            or_(Notice.expires_at.is_(None), Notice.expires_at > now),
        )
        stmt = (
            select(NoticeCategory, func.count(Notice.id))
            .outerjoin(Notice, active_notice_condition)
            .where(NoticeCategory.is_active.is_(True))
            .group_by(NoticeCategory.id)
            .order_by(NoticeCategory.display_order.asc(), NoticeCategory.name.asc())
        )
        return list(self.db.execute(stmt).all())
