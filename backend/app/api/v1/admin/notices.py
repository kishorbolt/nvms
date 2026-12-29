"""Protected administrator Notice management endpoints (with multipart uploads & expiry control)."""

from datetime import datetime
from typing import List, Optional
import uuid

import anyio
from fastapi import APIRouter, Body, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import db_session_dep, get_current_admin
from app.core.exceptions import ValidationError
from app.models.admin import Admin
from app.models.media import MediaType
from app.models.notice import NoticeStatus
from app.repositories.category_repository import CategoryRepository
from app.schemas.category import NoticeCategoryResponse
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.notice import (
    PRESET_VISIBILITY_DAYS,
    ExpirySweepResponse,
    NoticeAdminResponse,
    NoticeCreatePayload,
    NoticeRepublishPayload,
    NoticeUpdatePayload,
    VisibilityOptionItem,
    VisibilityOptionsResponse,
)
from app.services.notice_service import NoticeService
from app.services.storage_service import read_and_precheck_upload
from app.utils.datetime_utils import ensure_utc, format_ist_iso, get_display_timezone_name, utc_now

router = APIRouter(prefix="/notices", tags=["Admin Notice Management"])


def _parse_optional_uuid(value: Optional[str], field_name: str) -> Optional[uuid.UUID]:
    if value is None or not value.strip():
        return None
    try:
        return uuid.UUID(value.strip())
    except ValueError as exc:
        raise ValidationError(f"Invalid UUID for {field_name}") from exc


def _parse_optional_datetime(value: Optional[str], field_name: str) -> Optional[datetime]:
    if value is None or not value.strip():
        return None
    cleaned = value.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(cleaned)
        return ensure_utc(parsed)
    except ValueError as exc:
        raise ValidationError(
            f"Invalid ISO-8601 datetime format for {field_name}"
        ) from exc


def _parse_optional_int(value: Optional[str], field_name: str) -> Optional[int]:
    if value is None or not value.strip():
        return None
    try:
        return int(value.strip())
    except ValueError as exc:
        raise ValidationError(f"Invalid integer for {field_name}") from exc


@router.get(
    "/categories",
    response_model=List[NoticeCategoryResponse],
    summary="List active notice categories for admin editor",
)
def list_admin_categories(
    _: Admin = Depends(get_current_admin),
    db: Session = db_session_dep,
) -> List[NoticeCategoryResponse]:
    """Return all active notice categories."""
    repo = CategoryRepository(db)
    categories = repo.list_all_active()
    return [NoticeCategoryResponse.model_validate(cat) for cat in categories]


@router.get(
    "/visibility-options",
    response_model=VisibilityOptionsResponse,
    summary="Get supported notice visibility duration presets",
)
def get_visibility_options(
    _: Admin = Depends(get_current_admin),
) -> VisibilityOptionsResponse:
    """Return preset durations (1, 3, 7, 15, 30, 60 days), custom, and no-expiry options."""
    presets = [
        VisibilityOptionItem(
            label=f"{days} {'Day' if days == 1 else 'Days'}",
            days=days,
            mode="preset",
        )
        for days in PRESET_VISIBILITY_DAYS
    ]
    presets.append(VisibilityOptionItem(label="Custom Duration / Date", days=None, mode="custom"))
    presets.append(VisibilityOptionItem(label="No Expiry", days=None, mode="no_expiry"))
    return VisibilityOptionsResponse(display_timezone=get_display_timezone_name(), presets=presets)


@router.post(
    "/process-expired",
    response_model=ExpirySweepResponse,
    summary="Manually run expiry check and transition overdue notices",
)
def process_expired_notices(
    _: Admin = Depends(get_current_admin),
    db: Session = db_session_dep,
) -> ExpirySweepResponse:
    """Trigger immediate expiration of PUBLISHED notices past expires_at."""
    now = utc_now()
    service = NoticeService(db)
    count = service.process_expired_notices(now=now)
    return ExpirySweepResponse(
        expired_count=count,
        processed_at=now,
        processed_at_ist=format_ist_iso(now),
    )


@router.post(
    "",
    response_model=NoticeAdminResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new notice with optional image, PDF, and visibility duration",
)
async def create_notice(
    title: str = Form(..., min_length=3, max_length=255),
    description: str = Form(..., min_length=10, max_length=20000),
    category_id: str = Form(...),
    notice_status: NoticeStatus = Form(default=NoticeStatus.DRAFT, alias="status"),
    video_url: Optional[str] = Form(default=None),
    published_at: Optional[str] = Form(default=None),
    expires_at: Optional[str] = Form(default=None),
    visibility_duration_days: Optional[str] = Form(default=None),
    no_expiry: bool = Form(default=False),
    is_pinned: bool = Form(default=False),
    is_featured: bool = Form(default=False),
    featured_image_id: Optional[str] = Form(default=None),
    pdf_attachment_id: Optional[str] = Form(default=None),
    featured_image: Optional[UploadFile] = File(default=None),
    pdf_attachment: Optional[UploadFile] = File(default=None),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = db_session_dep,
) -> NoticeAdminResponse:
    """Create a notice (draft or published) with visibility duration and multipart attachments."""
    parsed_category_id = _parse_optional_uuid(category_id, "category_id")
    if parsed_category_id is None:
        raise ValidationError("category_id is required")

    try:
        payload = NoticeCreatePayload(
            title=title,
            description=description,
            category_id=parsed_category_id,
            status=notice_status,
            video_url=video_url,
            published_at=_parse_optional_datetime(published_at, "published_at"),
            expires_at=_parse_optional_datetime(expires_at, "expires_at"),
            visibility_duration_days=_parse_optional_int(
                visibility_duration_days, "visibility_duration_days"
            ),
            no_expiry=no_expiry,
            is_pinned=is_pinned,
            is_featured=is_featured,
            featured_image_id=_parse_optional_uuid(featured_image_id, "featured_image_id"),
            pdf_attachment_id=_parse_optional_uuid(pdf_attachment_id, "pdf_attachment_id"),
        )
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc

    prepared_img = (
        await read_and_precheck_upload(featured_image, expected_type=MediaType.IMAGE)
        if featured_image and featured_image.filename
        else None
    )
    prepared_pdf = (
        await read_and_precheck_upload(pdf_attachment, expected_type=MediaType.PDF)
        if pdf_attachment and pdf_attachment.filename
        else None
    )
    return await anyio.to_thread.run_sync(
        NoticeService(db).create_notice_sync,
        payload,
        current_admin,
        prepared_img,
        prepared_pdf,
    )


@router.get(
    "",
    response_model=PaginatedResponse[NoticeAdminResponse],
    summary="List all notices for administrators",
)
def list_admin_notices(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: Optional[NoticeStatus] = Query(default=None, alias="status"),
    category_id: Optional[uuid.UUID] = Query(default=None),
    search: Optional[str] = Query(default=None, max_length=200),
    is_pinned: Optional[bool] = Query(default=None),
    _: Admin = Depends(get_current_admin),
    db: Session = db_session_dep,
) -> PaginatedResponse[NoticeAdminResponse]:
    """List notices across all statuses (DRAFT, PUBLISHED, EXPIRED, ARCHIVED) with filtering."""
    service = NoticeService(db)
    return service.list_admin_notices(
        page=page,
        page_size=page_size,
        status=status_filter,
        category_id=category_id,
        search=search,
        is_pinned=is_pinned,
    )


@router.get(
    "/{notice_id}",
    response_model=NoticeAdminResponse,
    summary="Get full notice details for administrators",
)
def get_admin_notice(
    notice_id: uuid.UUID,
    _: Admin = Depends(get_current_admin),
    db: Session = db_session_dep,
) -> NoticeAdminResponse:
    """Retrieve a single notice regardless of status."""
    service = NoticeService(db)
    return service.get_admin_notice(notice_id)


@router.put(
    "/{notice_id}",
    response_model=NoticeAdminResponse,
    summary="Update an existing notice with optional media replacement and expiry settings",
)
async def update_notice(
    notice_id: uuid.UUID,
    title: Optional[str] = Form(default=None),
    description: Optional[str] = Form(default=None),
    category_id: Optional[str] = Form(default=None),
    notice_status: Optional[NoticeStatus] = Form(default=None, alias="status"),
    video_url: Optional[str] = Form(default=None),
    published_at: Optional[str] = Form(default=None),
    expires_at: Optional[str] = Form(default=None),
    visibility_duration_days: Optional[str] = Form(default=None),
    no_expiry: bool = Form(default=False),
    is_pinned: Optional[bool] = Form(default=None),
    is_featured: Optional[bool] = Form(default=None),
    featured_image_id: Optional[str] = Form(default=None),
    pdf_attachment_id: Optional[str] = Form(default=None),
    remove_featured_image: bool = Form(default=False),
    remove_pdf_attachment: bool = Form(default=False),
    remove_video_url: bool = Form(default=False),
    featured_image: Optional[UploadFile] = File(default=None),
    pdf_attachment: Optional[UploadFile] = File(default=None),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = db_session_dep,
) -> NoticeAdminResponse:
    """Update notice fields, status, expiry configuration, or uploaded attachments."""
    try:
        payload = NoticeUpdatePayload(
            title=title,
            description=description,
            category_id=_parse_optional_uuid(category_id, "category_id"),
            status=notice_status,
            video_url=video_url,
            published_at=_parse_optional_datetime(published_at, "published_at"),
            expires_at=_parse_optional_datetime(expires_at, "expires_at"),
            visibility_duration_days=_parse_optional_int(
                visibility_duration_days, "visibility_duration_days"
            ),
            no_expiry=no_expiry,
            is_pinned=is_pinned,
            is_featured=is_featured,
            featured_image_id=_parse_optional_uuid(featured_image_id, "featured_image_id"),
            pdf_attachment_id=_parse_optional_uuid(pdf_attachment_id, "pdf_attachment_id"),
            remove_featured_image=remove_featured_image,
            remove_pdf_attachment=remove_pdf_attachment,
            remove_video_url=remove_video_url,
        )
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc

    prepared_img = (
        await read_and_precheck_upload(featured_image, expected_type=MediaType.IMAGE)
        if featured_image and featured_image.filename
        else None
    )
    prepared_pdf = (
        await read_and_precheck_upload(pdf_attachment, expected_type=MediaType.PDF)
        if pdf_attachment and pdf_attachment.filename
        else None
    )
    return await anyio.to_thread.run_sync(
        NoticeService(db).update_notice_sync,
        notice_id,
        payload,
        current_admin,
        prepared_img,
        prepared_pdf,
    )


@router.delete(
    "/{notice_id}",
    response_model=MessageResponse,
    summary="Delete a notice",
)
def delete_notice(
    notice_id: uuid.UUID,
    _: Admin = Depends(get_current_admin),
    db: Session = db_session_dep,
) -> MessageResponse:
    """Permanently delete a notice from the database."""
    service = NoticeService(db)
    service.delete_notice(notice_id)
    return MessageResponse(message="Notice deleted successfully")


@router.patch(
    "/{notice_id}/publish",
    response_model=NoticeAdminResponse,
    summary="Publish a draft or republish/extend an expired notice",
)
def publish_notice(
    notice_id: uuid.UUID,
    payload: Optional[NoticeRepublishPayload] = Body(default=None),
    current_admin: Admin = Depends(get_current_admin),
    db: Session = db_session_dep,
) -> NoticeAdminResponse:
    """Set notice status to PUBLISHED, optionally extending visibility duration or expiry date."""
    service = NoticeService(db)
    return service.publish_notice(notice_id=notice_id, admin=current_admin, payload=payload)


@router.patch(
    "/{notice_id}/archive",
    response_model=NoticeAdminResponse,
    summary="Archive a notice",
)
def archive_notice(
    notice_id: uuid.UUID,
    current_admin: Admin = Depends(get_current_admin),
    db: Session = db_session_dep,
) -> NoticeAdminResponse:
    """Set notice status to ARCHIVED so it is removed from public listings."""
    service = NoticeService(db)
    return service.archive_notice(notice_id=notice_id, admin=current_admin)
