"""Repository for future School Portfolio CMS entities (SchoolProfile & Gallery)."""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.gallery import Gallery
from app.models.school_profile import SchoolProfile


class PortfolioRepository:
    """Encapsulates read queries for SchoolProfile and Gallery."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_school_profile(self) -> Optional[SchoolProfile]:
        stmt = select(SchoolProfile).limit(1)
        return self.db.scalar(stmt)

    def list_published_gallery(
        self,
        category: Optional[str] = None,
        limit: int = 50,
    ) -> List[Gallery]:
        filters = [Gallery.is_published.is_(True)]
        if category and category.strip():
            filters.append(Gallery.category == category.strip())

        stmt = (
            select(Gallery)
            .options(joinedload(Gallery.media))
            .where(*filters)
            .order_by(Gallery.display_order.asc(), Gallery.created_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).unique().all())
