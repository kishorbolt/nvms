"""Protected administrator media management endpoints."""

from typing import Optional
import uuid

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.database.session import get_db
from app.models.admin import Admin
from app.models.media import MediaType
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.media import MediaResponse
from app.services.media_service import MediaService

router = APIRouter(prefix="/media", tags=["Admin Media Management"])


@router.post(
    "/upload",
    response_model=MediaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload an image or PDF file",
)
async def upload_media(
    file: UploadFile = File(...),
    media_type: Optional[MediaType] = Query(default=None),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MediaResponse:
    """Validate and store an image (.jpg, .png, .webp) or PDF document."""
    service = MediaService(db)
    media = await service.upload_media(file, admin=current_admin, expected_type=media_type)
    return MediaResponse.model_validate(media)


@router.get(
    "",
    response_model=PaginatedResponse[MediaResponse],
    summary="List uploaded media assets",
)
def list_media(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    media_type: Optional[MediaType] = Query(default=None),
    search: Optional[str] = Query(default=None, max_length=200),
    _: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[MediaResponse]:
    """List uploaded images and PDFs with optional filtering."""
    service = MediaService(db)
    return service.list_media(
        page=page,
        page_size=page_size,
        media_type=media_type,
        search=search,
    )


@router.delete(
    "/{media_id}",
    response_model=MessageResponse,
    summary="Delete a media asset",
)
def delete_media(
    media_id: uuid.UUID,
    _: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete a media record and remove its stored file."""
    service = MediaService(db)
    service.delete_media(media_id)
    return MessageResponse(message="Media asset deleted successfully")
