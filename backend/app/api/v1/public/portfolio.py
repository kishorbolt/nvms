"""Public read-only endpoints for School Profile and Gallery CMS data."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.repositories.portfolio_repository import PortfolioRepository
from app.schemas.portfolio import GalleryItemResponse, SchoolProfileResponse

router = APIRouter(tags=["Public School Portfolio"])


@router.get(
    "/school-profile",
    response_model=SchoolProfileResponse,
    summary="Get school profile information",
)
def get_school_profile(db: Session = Depends(get_db)) -> SchoolProfileResponse:
    """Retrieve institutional profile metadata stored in PostgreSQL."""
    repo = PortfolioRepository(db)
    profile = repo.get_school_profile()
    if not profile:
        raise NotFoundError("School profile has not been initialized yet")
    return SchoolProfileResponse.model_validate(profile)


@router.get(
    "/gallery",
    response_model=List[GalleryItemResponse],
    summary="List published gallery photographs",
)
def list_gallery(
    category: Optional[str] = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> List[GalleryItemResponse]:
    """Retrieve published campus and event photographs."""
    repo = PortfolioRepository(db)
    items = repo.list_published_gallery(category=category, limit=limit)
    return [GalleryItemResponse.model_validate(item) for item in items]
