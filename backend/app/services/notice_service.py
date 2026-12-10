"""Business logic service for public and administrator notice operations."""

from datetime import datetime, timedelta
from typing import List, Optional, Tuple
import uuid

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.models.admin import Admin
from app.models.media import MediaType
from app.models.notice import Notice, NoticeStatus
from app.repositories.category_repository import CategoryRepository
from app.repositories.media_repository import MediaRepository
from app.repositories.notice_repository import NoticeRepository
from app.schemas.category import NoticeCategoryPublicResponse
from app.schemas.common import PaginatedResponse
from app.schemas.notice import (
    NoticeAdminResponse,
    NoticeCreatePayload,
    NoticePublicResponse,
    NoticeRepublishPayload,
    NoticeUpdatePayload,
)
from app.services.media_service import MediaService
from app.utils.datetime_utils import ensure_utc, utc_now
from app.utils.pagination import build_pagination_meta
from app.utils.slugify import generate_unique_slug


class NoticeService:
    """Encapsulates all business rules for Digital Notice Board notices."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.notice_repo = NoticeRepository(db)
        self.category_repo = CategoryRepository(db)
        self.media_repo = MediaRepository(db)
        self.media_service = MediaService(db)

    def _validate_category(self, category_id: uuid.UUID) -> None:
        category = self.category_repo.get_by_id(category_id)
        if not category or not category.is_active:
            raise NotFoundError("Selected notice category does not exist or is inactive")

    def _validate_media_reference(
        self,
        media_id: Optional[uuid.UUID],
        expected_type: MediaType,
    ) -> Optional[uuid.UUID]:
        if media_id is None:
            return None
        media = self.media_repo.get_by_id(media_id)
        if not media:
            raise NotFoundError(f"Referenced {expected_type.value} media record not found")
        if media.media_type != expected_type:
            raise ValidationError(
                f"Referenced media must be of type {expected_type.value}"
            )
        return media.id

    @staticmethod
    def _resolve_expiry_fields(
        published_at: Optional[datetime],
        visibility_duration_days: Optional[int],
        expires_at: Optional[datetime],
        no_expiry: bool,
    ) -> Tuple[Optional[datetime], Optional[int]]:
        """Compute UTC expires_at and visibility_duration_days from configuration."""
        if no_expiry:
            return None, None

        normalized_pub = ensure_utc(published_at)
        normalized_exp = ensure_utc(expires_at)

        if normalized_exp is not None:
            if normalized_pub is not None and normalized_exp <= normalized_pub:
                raise ValidationError("Expiry date must be after the publication date")
            return normalized_exp, visibility_duration_days

        if visibility_duration_days is not None:
            if normalized_pub is not None:
                return normalized_pub + timedelta(days=visibility_duration_days), visibility_duration_days
            return None, visibility_duration_days

        return None, None

    async def create_notice(
        self,
        payload: NoticeCreatePayload,
        admin: Admin,
        featured_image_file: Optional[UploadFile] = None,
        pdf_attachment_file: Optional[UploadFile] = None,
    ) -> NoticeAdminResponse:
        self._validate_category(payload.category_id)

        featured_image_id = self._validate_media_reference(
            payload.featured_image_id, MediaType.IMAGE
        )
        pdf_attachment_id = self._validate_media_reference(
            payload.pdf_attachment_id, MediaType.PDF
        )

        if featured_image_file and featured_image_file.filename:
            uploaded_img = await self.media_service.upload_media(
                featured_image_file, admin=admin, expected_type=MediaType.IMAGE
            )
            featured_image_id = uploaded_img.id

        if pdf_attachment_file and pdf_attachment_file.filename:
            uploaded_pdf = await self.media_service.upload_media(
                pdf_attachment_file, admin=admin, expected_type=MediaType.PDF
            )
            pdf_attachment_id = uploaded_pdf.id

        published_at = ensure_utc(payload.published_at)
        if payload.status == NoticeStatus.PUBLISHED and published_at is None:
            published_at = utc_now()

        expires_at, duration_days = self._resolve_expiry_fields(
            published_at=published_at,
            visibility_duration_days=payload.visibility_duration_days,
            expires_at=payload.expires_at,
            no_expiry=payload.no_expiry,
        )

        notice = Notice(
            title=payload.title,
            slug=generate_unique_slug(payload.title),
            description=payload.description,
            category_id=payload.category_id,
            featured_image_id=featured_image_id,
            pdf_attachment_id=pdf_attachment_id,
            video_url=payload.video_url,
            published_at=published_at,
            visibility_duration_days=duration_days,
            expires_at=expires_at,
            status=payload.status,
            is_pinned=payload.is_pinned,
            is_featured=payload.is_featured,
            created_by_id=admin.id,
            updated_by_id=admin.id,
        )
        created = self.notice_repo.create(notice)
        return NoticeAdminResponse.model_validate(created)

    async def update_notice(
        self,
        notice_id: uuid.UUID,
        payload: NoticeUpdatePayload,
        admin: Admin,
        featured_image_file: Optional[UploadFile] = None,
        pdf_attachment_file: Optional[UploadFile] = None,
    ) -> NoticeAdminResponse:
        notice = self.notice_repo.get_by_id(notice_id)
        if not notice:
            raise NotFoundError("Notice not found")

        if payload.category_id is not None:
            self._validate_category(payload.category_id)
            notice.category_id = payload.category_id

        if payload.title is not None:
            notice.title = payload.title.strip()
        if payload.description is not None:
            notice.description = payload.description.strip()
        if payload.clear_video_url:
            notice.video_url = None
        elif payload.video_url is not None:
            notice.video_url = payload.video_url
        if payload.is_pinned is not None:
            notice.is_pinned = payload.is_pinned
        if payload.is_featured is not None:
            notice.is_featured = payload.is_featured

        if payload.remove_featured_image:
            notice.featured_image_id = None
        elif payload.featured_image_id is not None:
            notice.featured_image_id = self._validate_media_reference(
                payload.featured_image_id, MediaType.IMAGE
            )

        if payload.remove_pdf_attachment:
            notice.pdf_attachment_id = None
        elif payload.pdf_attachment_id is not None:
            notice.pdf_attachment_id = self._validate_media_reference(
                payload.pdf_attachment_id, MediaType.PDF
            )

        if featured_image_file and featured_image_file.filename:
            uploaded_img = await self.media_service.upload_media(
                featured_image_file, admin=admin, expected_type=MediaType.IMAGE
            )
            notice.featured_image_id = uploaded_img.id

        if pdf_attachment_file and pdf_attachment_file.filename:
            uploaded_pdf = await self.media_service.upload_media(
                pdf_attachment_file, admin=admin, expected_type=MediaType.PDF
            )
            notice.pdf_attachment_id = uploaded_pdf.id

        if payload.published_at is not None:
            notice.published_at = ensure_utc(payload.published_at)

        if payload.status is not None:
            previous_status = notice.status
            notice.status = payload.status
            if payload.status == NoticeStatus.PUBLISHED:
                if previous_status == NoticeStatus.EXPIRED and payload.published_at is None:
                    notice.published_at = utc_now()
                elif notice.published_at is None:
                    notice.published_at = utc_now()

        # Resolve expiry configuration changes
        if payload.no_expiry:
            notice.visibility_duration_days = None
            notice.expires_at = None
        elif payload.expires_at is not None:
            notice.expires_at = ensure_utc(payload.expires_at)
            notice.visibility_duration_days = payload.visibility_duration_days
        elif payload.visibility_duration_days is not None:
            notice.visibility_duration_days = payload.visibility_duration_days
            anchor = ensure_utc(notice.published_at)
            if anchor is None and notice.status == NoticeStatus.PUBLISHED:
                anchor = utc_now()
                notice.published_at = anchor
            if anchor is not None:
                notice.expires_at = anchor + timedelta(days=payload.visibility_duration_days)
            else:
                notice.expires_at = None
        elif (
            notice.status == NoticeStatus.PUBLISHED
            and notice.visibility_duration_days is not None
            and (notice.expires_at is None or ensure_utc(notice.expires_at) <= utc_now())
        ):
            anchor = ensure_utc(notice.published_at) or utc_now()
            notice.published_at = anchor
            notice.expires_at = anchor + timedelta(days=notice.visibility_duration_days)

        pub_utc = ensure_utc(notice.published_at)
        exp_utc = ensure_utc(notice.expires_at)
        if pub_utc and exp_utc and exp_utc <= pub_utc:
            raise ValidationError("Expiry date must be after the publication date")

        notice.updated_by_id = admin.id
        updated = self.notice_repo.update(notice)
        return NoticeAdminResponse.model_validate(updated)

    def get_admin_notice(self, notice_id: uuid.UUID) -> NoticeAdminResponse:
        notice = self.notice_repo.get_by_id(notice_id)
        if not notice:
            raise NotFoundError("Notice not found")
        return NoticeAdminResponse.model_validate(notice)

    def list_admin_notices(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[NoticeStatus] = None,
        category_id: Optional[uuid.UUID] = None,
        search: Optional[str] = None,
        is_pinned: Optional[bool] = None,
    ) -> PaginatedResponse[NoticeAdminResponse]:
        items, total = self.notice_repo.list_admin(
            page=page,
            page_size=page_size,
            status=status,
            category_id=category_id,
            search=search,
            is_pinned=is_pinned,
        )
        return PaginatedResponse(
            items=[NoticeAdminResponse.model_validate(item) for item in items],
            meta=build_pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    def delete_notice(self, notice_id: uuid.UUID) -> None:
        notice = self.notice_repo.get_by_id(notice_id)
        if not notice:
            raise NotFoundError("Notice not found")
        self.notice_repo.delete(notice)

    def publish_notice(
        self,
        notice_id: uuid.UUID,
        admin: Admin,
        payload: Optional[NoticeRepublishPayload] = None,
    ) -> NoticeAdminResponse:
        notice = self.notice_repo.get_by_id(notice_id)
        if not notice:
            raise NotFoundError("Notice not found")

        now = utc_now()
        was_expired = notice.status == NoticeStatus.EXPIRED or (
            notice.expires_at is not None and (ensure_utc(notice.expires_at) or now) <= now
        )

        if notice.published_at is None or was_expired:
            notice.published_at = now
        else:
            notice.published_at = ensure_utc(notice.published_at)

        if payload is not None:
            if payload.no_expiry:
                notice.visibility_duration_days = None
                notice.expires_at = None
            elif payload.expires_at is not None:
                notice.visibility_duration_days = None
                notice.expires_at = ensure_utc(payload.expires_at)
            elif payload.visibility_duration_days is not None:
                notice.visibility_duration_days = payload.visibility_duration_days
                notice.expires_at = notice.published_at + timedelta(days=payload.visibility_duration_days)
            elif was_expired and notice.visibility_duration_days is not None:
                notice.expires_at = notice.published_at + timedelta(days=notice.visibility_duration_days)
        else:
            if notice.visibility_duration_days is not None and (notice.expires_at is None or was_expired):
                notice.expires_at = notice.published_at + timedelta(days=notice.visibility_duration_days)

        exp_utc = ensure_utc(notice.expires_at)
        if exp_utc is not None and exp_utc <= now:
            raise ValidationError(
                "Cannot publish a notice whose expiry date is in the past; provide a new duration, future expires_at, or no_expiry=true"
            )
        if notice.published_at and exp_utc is not None and exp_utc <= notice.published_at:
            raise ValidationError("Expiry date must be after the publication date")

        notice.status = NoticeStatus.PUBLISHED
        notice.updated_by_id = admin.id
        updated = self.notice_repo.update(notice)
        return NoticeAdminResponse.model_validate(updated)

    def archive_notice(self, notice_id: uuid.UUID, admin: Admin) -> NoticeAdminResponse:
        notice = self.notice_repo.get_by_id(notice_id)
        if not notice:
            raise NotFoundError("Notice not found")
        notice.status = NoticeStatus.ARCHIVED
        notice.updated_by_id = admin.id
        updated = self.notice_repo.update(notice)
        return NoticeAdminResponse.model_validate(updated)

    def process_expired_notices(self, now: Optional[datetime] = None) -> int:
        """Transition all overdue PUBLISHED notices to EXPIRED."""
        return self.notice_repo.expire_overdue_notices(now=now)

    def list_public_notices(
        self,
        page: int = 1,
        page_size: int = 12,
        category_slug: Optional[str] = None,
        category_id: Optional[uuid.UUID] = None,
        search: Optional[str] = None,
        pinned_only: bool = False,
    ) -> PaginatedResponse[NoticePublicResponse]:
        items, total = self.notice_repo.list_public(
            page=page,
            page_size=page_size,
            category_slug=category_slug,
            category_id=category_id,
            search=search,
            pinned_only=pinned_only,
        )
        return PaginatedResponse(
            items=[NoticePublicResponse.model_validate(item) for item in items],
            meta=build_pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    def get_public_notice(self, notice_id: uuid.UUID) -> NoticePublicResponse:
        notice = self.notice_repo.get_public_by_id(notice_id)
        if not notice:
            raise NotFoundError("Notice not found or no longer active")
        return NoticePublicResponse.model_validate(notice)

    def list_featured_public_notices(self, limit: int = 6) -> List[NoticePublicResponse]:
        items = self.notice_repo.list_featured_public(limit=limit)
        return [NoticePublicResponse.model_validate(item) for item in items]

    def list_public_categories(self) -> List[NoticeCategoryPublicResponse]:
        rows = self.category_repo.list_public_with_counts()
        result: List[NoticeCategoryPublicResponse] = []
        for category, count in rows:
            result.append(
                NoticeCategoryPublicResponse(
                    id=category.id,
                    name=category.name,
                    slug=category.slug,
                    description=category.description,
                    display_order=category.display_order,
                    is_active=category.is_active,
                    published_notice_count=int(count or 0),
                )
            )
        return result
