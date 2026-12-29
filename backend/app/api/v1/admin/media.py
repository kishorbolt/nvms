"""Protected administrator media management endpoints."""

from typing import Optional
import uuid

import anyio
from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import db_session_dep, get_current_admin
from app.models.admin import Admin
from app.models.media import MediaType
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.media import MediaResponse
from app.services.media_service import MediaService
from app.services.storage_service import read_and_precheck_upload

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
    db: Session = db_session_dep,
) -> MediaResponse:
    """Validate and store an image (.jpg, .png, .webp) or PDF document without blocking the event loop."""
    prepared = await read_and_precheck_upload(file, expected_type=media_type)
    media = await anyio.to_thread.run_sync(
        MediaService(db).persist_media_from_prepared, prepared, current_admin
    )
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
    db: Session = db_session_dep,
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
    db: Session = db_session_dep,
) -> MessageResponse:
    """Delete a media record and remove its stored file."""
    service = MediaService(db)
    service.delete_media(media_id)
    return MessageResponse(message="Media asset deleted successfully")
