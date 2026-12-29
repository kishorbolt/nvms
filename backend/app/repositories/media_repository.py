"""Repository for Media database operations."""

from typing import List, Optional, Tuple
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.gallery import Gallery
from app.models.media import Media, MediaType


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class MediaRepository:
    """Encapsulates CRUD queries for uploaded media metadata."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, media_id: uuid.UUID) -> Optional[Media]:
        return self.db.get(Media, media_id)

    def count_gallery_references(self, media_id: uuid.UUID) -> int:
        stmt = select(func.count(Gallery.id)).where(Gallery.media_id == media_id)
        return int(self.db.scalar(stmt) or 0)

    def create(self, media: Media) -> Media:
        self.db.add(media)
        self.db.commit()
        self.db.refresh(media)
        return media

    def list_paginated(
        self,
        page: int = 1,
        page_size: int = 20,
        media_type: Optional[MediaType] = None,
        search: Optional[str] = None,
    ) -> Tuple[List[Media], int]:
        filters = []
        if media_type is not None:
            filters.append(Media.media_type == media_type)
        if search and search.strip():
            term = f"%{_escape_like(search.strip())}%"
            filters.append(Media.original_filename.ilike(term, escape="\\"))

        count_stmt = select(func.count(Media.id)).where(*filters)
        total = self.db.scalar(count_stmt) or 0

        stmt = (
            select(Media)
            .where(*filters)
            .order_by(Media.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(stmt).all())
        return items, total

    def count_all(self) -> int:
        return self.db.scalar(select(func.count(Media.id))) or 0

    def delete(self, media: Media) -> None:
        self.db.delete(media)
        self.db.commit()
