"""Public read-only Notice Board API endpoints."""

from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.category import NoticeCategoryPublicResponse
from app.schemas.common import PaginatedResponse
from app.schemas.notice import NoticePublicResponse
from app.services.notice_service import NoticeService

router = APIRouter(prefix="/notices", tags=["Public Notice Board"])


@router.get(
    "",
    response_model=PaginatedResponse[NoticePublicResponse],
    summary="List published public notices",
)
def list_public_notices(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    category_slug: Optional[str] = Query(default=None),
    category_id: Optional[uuid.UUID] = Query(default=None),
    search: Optional[str] = Query(default=None, max_length=200),
    pinned_only: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> PaginatedResponse[NoticePublicResponse]:
    """Retrieve paginated active published notices (excluding drafts, archived, and expired)."""
    service = NoticeService(db)
    return service.list_public_notices(
        page=page,
        page_size=page_size,
        category_slug=category_slug,
        category_id=category_id,
        search=search,
        pinned_only=pinned_only,
    )


@router.get(
    "/featured",
    response_model=List[NoticePublicResponse],
    summary="List featured and pinned public notices",
)
def list_featured_notices(
    limit: int = Query(default=6, ge=1, le=20),
    db: Session = Depends(get_db),
) -> List[NoticePublicResponse]:
    """Retrieve featured and pinned active notices for homepage highlights."""
    service = NoticeService(db)
    return service.list_featured_public_notices(limit=limit)


@router.get(
    "/categories",
    response_model=List[NoticeCategoryPublicResponse],
    summary="List notice categories with active notice counts",
)
def list_public_categories(
    db: Session = Depends(get_db),
) -> List[NoticeCategoryPublicResponse]:
    """Retrieve all active notice categories and counts of published notices."""
    service = NoticeService(db)
    return service.list_public_categories()


@router.get(
    "/{notice_id}",
    response_model=NoticePublicResponse,
    summary="Get details of a single published notice",
)
def get_public_notice(
    notice_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> NoticePublicResponse:
    """Retrieve a single active published notice with image, PDF, and video details."""
    service = NoticeService(db)
    return service.get_public_notice(notice_id)
