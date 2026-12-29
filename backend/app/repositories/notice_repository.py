"""Repository for Notice database operations."""

from datetime import datetime
from typing import List, Optional, Tuple
import uuid

from sqlalchemy import and_, case, func, or_, select, update
from sqlalchemy.orm import Session, joinedload

from app.models.notice import Notice, NoticeStatus
from app.models.notice_category import NoticeCategory
from app.utils.datetime_utils import ensure_utc, utc_now


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class NoticeRepository:
    """Encapsulates public, admin, and analytics queries for school notices."""

    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _base_loaded_query():
        return select(Notice).options(
            joinedload(Notice.category),
            joinedload(Notice.featured_image),
            joinedload(Notice.pdf_attachment),
        )

    @staticmethod
    def _public_visibility_filters(now: datetime):
        utc_point = ensure_utc(now) or utc_now()
        return [
            Notice.status == NoticeStatus.PUBLISHED,
            or_(Notice.published_at.is_(None), Notice.published_at <= utc_point),
            or_(Notice.expires_at.is_(None), Notice.expires_at > utc_point),
        ]

    def get_by_id(self, notice_id: uuid.UUID) -> Optional[Notice]:
        stmt = self._base_loaded_query().where(Notice.id == notice_id)
        return self.db.scalar(stmt)

    def get_public_by_id(self, notice_id: uuid.UUID) -> Optional[Notice]:
        now = utc_now()
        stmt = self._base_loaded_query().where(
            Notice.id == notice_id,
            *self._public_visibility_filters(now),
        )
        return self.db.scalar(stmt)

    def create(self, notice: Notice) -> Notice:
        self.db.add(notice)
        self.db.commit()
        return self.get_by_id(notice.id)  # type: ignore[return-value]

    def update(self, notice: Notice) -> Notice:
        self.db.add(notice)
        self.db.commit()
        return self.get_by_id(notice.id)  # type: ignore[return-value]

    def delete(self, notice: Notice) -> None:
        self.db.delete(notice)
        self.db.commit()

    def list_public(
        self,
        page: int = 1,
        page_size: int = 12,
        category_slug: Optional[str] = None,
        category_id: Optional[uuid.UUID] = None,
        search: Optional[str] = None,
        pinned_only: bool = False,
    ) -> Tuple[List[Notice], int]:
        now = utc_now()
        filters = self._public_visibility_filters(now)

        if category_id is not None:
            filters.append(Notice.category_id == category_id)
        if category_slug and category_slug.strip():
            filters.append(NoticeCategory.slug == category_slug.strip())
        if pinned_only:
            filters.append(Notice.is_pinned.is_(True))
        if search and search.strip():
            term = f"%{_escape_like(search.strip())}%"
            filters.append(
                or_(
                    Notice.title.ilike(term, escape="\\"),
                    Notice.description.ilike(term, escape="\\"),
                )
            )

        stmt = (
            select(Notice, func.count(Notice.id).over().label("_total_count"))
            .options(
                joinedload(Notice.category),
                joinedload(Notice.featured_image),
                joinedload(Notice.pdf_attachment),
            )
            .join(Notice.category)
            .where(*filters)
            .order_by(
                Notice.is_pinned.desc(),
                func.coalesce(Notice.published_at, Notice.created_at).desc(),
                Notice.created_at.desc(),
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = self.db.execute(stmt).unique().all()
        if rows:
            items = [row[0] for row in rows]
            total = int(rows[0][1] or 0)
            return items, total

        if page == 1:
            return [], 0

        count_stmt = select(func.count(Notice.id)).join(Notice.category).where(*filters)
        total = self.db.scalar(count_stmt) or 0
        return [], int(total)

    def list_featured_public(self, limit: int = 6) -> List[Notice]:
        now = utc_now()
        filters = self._public_visibility_filters(now)
        filters.append(or_(Notice.is_featured.is_(True), Notice.is_pinned.is_(True)))

        stmt = (
            self._base_loaded_query()
            .where(*filters)
            .order_by(
                Notice.is_pinned.desc(),
                Notice.is_featured.desc(),
                func.coalesce(Notice.published_at, Notice.created_at).desc(),
            )
            .limit(limit)
        )
        return list(self.db.scalars(stmt).unique().all())

    def list_admin(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[NoticeStatus] = None,
        category_id: Optional[uuid.UUID] = None,
        search: Optional[str] = None,
        is_pinned: Optional[bool] = None,
    ) -> Tuple[List[Notice], int]:
        now = utc_now()
        filters = []
        if status is not None:
            if status == NoticeStatus.EXPIRED:
                filters.append(
                    or_(
                        Notice.status == NoticeStatus.EXPIRED,
                        and_(
                            Notice.status == NoticeStatus.PUBLISHED,
                            Notice.expires_at.is_not(None),
                            Notice.expires_at <= now,
                        ),
                    )
                )
            elif status == NoticeStatus.PUBLISHED:
                # Active published notices only (matches dashboard published_notices count)
                filters.append(Notice.status == NoticeStatus.PUBLISHED)
                filters.append(or_(Notice.expires_at.is_(None), Notice.expires_at > now))
            else:
                filters.append(Notice.status == status)
        if category_id is not None:
            filters.append(Notice.category_id == category_id)
        if is_pinned is not None:
            filters.append(Notice.is_pinned.is_(is_pinned))
        if search and search.strip():
            term = f"%{_escape_like(search.strip())}%"
            filters.append(
                or_(
                    Notice.title.ilike(term, escape="\\"),
                    Notice.description.ilike(term, escape="\\"),
                )
            )

        count_stmt = select(func.count(Notice.id)).where(*filters)
        total = self.db.scalar(count_stmt) or 0

        stmt = (
            self._base_loaded_query()
            .where(*filters)
            .order_by(
                Notice.is_pinned.desc(),
                Notice.updated_at.desc(),
                Notice.created_at.desc(),
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(stmt).unique().all())
        return items, total

    def list_recent_admin(self, limit: int = 5) -> List[Notice]:
        stmt = (
            self._base_loaded_query()
            .order_by(Notice.updated_at.desc(), Notice.created_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).unique().all())

    def expire_overdue_notices(self, now: Optional[datetime] = None, commit: bool = True) -> int:
        """Transition all PUBLISHED notices whose expires_at <= now to EXPIRED."""
        cutoff = ensure_utc(now) or utc_now()
        stmt = (
            update(Notice)
            .where(
                Notice.status == NoticeStatus.PUBLISHED,
                Notice.expires_at.is_not(None),
                Notice.expires_at <= cutoff,
            )
            .values(status=NoticeStatus.EXPIRED, updated_at=cutoff)
        )
        result = self.db.execute(stmt)
        if commit:
            self.db.commit()
        return int(result.rowcount or 0)

    def get_dashboard_counts(self) -> dict:
        now = utc_now()
        active_published = and_(
            Notice.status == NoticeStatus.PUBLISHED,
            or_(Notice.expires_at.is_(None), Notice.expires_at > now),
        )
        scheduled_published = and_(
            Notice.status == NoticeStatus.PUBLISHED,
            Notice.published_at.is_not(None),
            Notice.published_at > now,
            or_(Notice.expires_at.is_(None), Notice.expires_at > now),
        )
        expired_or_overdue = or_(
            Notice.status == NoticeStatus.EXPIRED,
            and_(
                Notice.status == NoticeStatus.PUBLISHED,
                Notice.expires_at.is_not(None),
                Notice.expires_at <= now,
            ),
        )
        stmt = select(
            func.count(Notice.id).label("total"),
            func.coalesce(
                func.sum(case((active_published, 1), else_=0)),
                0,
            ).label("published"),
            func.coalesce(
                func.sum(case((scheduled_published, 1), else_=0)),
                0,
            ).label("scheduled"),
            func.coalesce(
                func.sum(case((Notice.status == NoticeStatus.DRAFT, 1), else_=0)),
                0,
            ).label("draft"),
            func.coalesce(
                func.sum(case((Notice.status == NoticeStatus.ARCHIVED, 1), else_=0)),
                0,
            ).label("archived"),
            func.coalesce(
                func.sum(case((Notice.is_pinned.is_(True), 1), else_=0)),
                0,
            ).label("pinned"),
            func.coalesce(
                func.sum(case((expired_or_overdue, 1), else_=0)),
                0,
            ).label("expired"),
        )
        row = self.db.execute(stmt).one()
        return {
            "total_notices": int(row.total or 0),
            "published_notices": int(row.published or 0),
            "scheduled_notices": int(row.scheduled or 0),
            "draft_notices": int(row.draft or 0),
            "archived_notices": int(row.archived or 0),
            "pinned_notices": int(row.pinned or 0),
            "expired_notices": int(row.expired or 0),
        }

    def get_category_breakdown(self) -> list:
        now = utc_now()
        # Consistent with dashboard published_notices and admin status=PUBLISHED filter:
        # counts all non-expired PUBLISHED notices (both live and future-scheduled).
        non_expired_published = and_(
            Notice.status == NoticeStatus.PUBLISHED,
            or_(Notice.expires_at.is_(None), Notice.expires_at > now),
        )
        stmt = (
            select(
                NoticeCategory.id,
                NoticeCategory.name,
                NoticeCategory.slug,
                func.count(Notice.id).label("total_count"),
                func.coalesce(
                    func.sum(case((non_expired_published, 1), else_=0)),
                    0,
                ).label("published_count"),
            )
            .outerjoin(Notice, Notice.category_id == NoticeCategory.id)
            .where(NoticeCategory.is_active.is_(True))
            .group_by(NoticeCategory.id)
            .order_by(NoticeCategory.display_order.asc(), NoticeCategory.name.asc())
        )
        rows = self.db.execute(stmt).all()
        return [
            {
                "category_id": str(row.id),
                "category_name": row.name,
                "category_slug": row.slug,
                "total_count": int(row.total_count or 0),
                "published_count": int(row.published_count or 0),
            }
            for row in rows
        ]
