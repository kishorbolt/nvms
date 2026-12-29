"""Business logic service for public and administrator notice operations."""

from datetime import datetime, timedelta
from typing import List, Optional, Tuple
import uuid

from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppException, ConflictError, NotFoundError, ValidationError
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
from app.services.media_service import MediaService, cleanup_stored_objects
from app.services.storage_service import (
    PreparedUploadBytes,
    StoredFileResult,
    read_and_precheck_upload,
    validate_and_persist_prepared,
)
from app.utils.datetime_utils import ensure_utc, utc_now
from app.utils.pagination import build_pagination_meta
from app.utils.public_cache import public_notice_cache
from app.utils.slugify import generate_unique_slug


def _raise_if_cleanup_failed(failed_keys: List[str], exc: Exception) -> None:
    if failed_keys:
        raise AppException(
            status_code=500,
            detail=(
                "Operation failed and storage cleanup also failed for: "
                f"{', '.join(failed_keys)}. Manual cleanup required."
            ),
            code="MEDIA_ORPHAN_CLEANUP_FAILED",
        ) from exc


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

    @staticmethod
    def _validate_create_status(status: NoticeStatus, expires_at: Optional[datetime], now: datetime) -> None:
        if status not in {NoticeStatus.DRAFT, NoticeStatus.PUBLISHED}:
            raise ValidationError(
                "Notices can only be created as DRAFT or PUBLISHED; EXPIRED is system-managed and ARCHIVED requires the archive endpoint."
            )
        if status == NoticeStatus.PUBLISHED and expires_at is not None and expires_at <= now:
            raise ValidationError(
                "Cannot create a PUBLISHED notice whose expiry date is in the past."
            )

    @staticmethod
    def _validate_update_status_transition(
        current_status: NoticeStatus,
        requested_status: Optional[NoticeStatus],
    ) -> bool:
        """Validate update status changes; returns True when transitioning DRAFT -> PUBLISHED."""
        if requested_status is None or requested_status == current_status:
            return False
        if requested_status == NoticeStatus.EXPIRED:
            raise ValidationError("EXPIRED is a system-managed status and cannot be set manually.")
        if requested_status == NoticeStatus.ARCHIVED:
            raise ValidationError("Use PATCH /api/v1/admin/notices/{notice_id}/archive to archive a notice.")
        if requested_status == NoticeStatus.PUBLISHED:
            if current_status in {NoticeStatus.EXPIRED, NoticeStatus.ARCHIVED}:
                raise ValidationError(
                    "Use PATCH /api/v1/admin/notices/{notice_id}/publish to publish or republish this notice."
                )
            return True
        # Allowed: PUBLISHED -> DRAFT (unpublish back to draft)
        if requested_status == NoticeStatus.DRAFT and current_status == NoticeStatus.PUBLISHED:
            return False
        raise ValidationError(
            f"Unsupported status transition from {current_status.value} to {requested_status.value}."
        )

    def create_notice_sync(
        self,
        payload: NoticeCreatePayload,
        admin: Admin,
        prepared_image: Optional[PreparedUploadBytes] = None,
        prepared_pdf: Optional[PreparedUploadBytes] = None,
    ) -> NoticeAdminResponse:
        """Atomically validate, store files, and commit notice + media in ONE transaction."""
        now = utc_now()
        self._validate_category(payload.category_id)
        featured_image_id = self._validate_media_reference(payload.featured_image_id, MediaType.IMAGE)
        pdf_attachment_id = self._validate_media_reference(payload.pdf_attachment_id, MediaType.PDF)

        published_at = ensure_utc(payload.published_at)
        if payload.status == NoticeStatus.PUBLISHED and published_at is None:
            published_at = now

        expires_at, duration_days = self._resolve_expiry_fields(
            published_at=published_at,
            visibility_duration_days=payload.visibility_duration_days,
            expires_at=payload.expires_at,
            no_expiry=payload.no_expiry,
        )
        self._validate_create_status(payload.status, expires_at, now)

        stored_files: List[StoredFileResult] = []
        stored_img: Optional[StoredFileResult] = None
        stored_pdf: Optional[StoredFileResult] = None
        try:
            if prepared_image is not None:
                stored_img = validate_and_persist_prepared(prepared_image)
                stored_files.append(stored_img)
            if prepared_pdf is not None:
                stored_pdf = validate_and_persist_prepared(prepared_pdf)
                stored_files.append(stored_pdf)

            # Single DB transaction for Media + Notice (no premature commits!)
            img_model = self.media_service.build_media_model(stored_img, admin) if stored_img else None
            pdf_model = self.media_service.build_media_model(stored_pdf, admin) if stored_pdf else None
            if img_model is not None:
                self.db.add(img_model)
            if pdf_model is not None:
                self.db.add(pdf_model)
            if img_model is not None or pdf_model is not None:
                self.db.flush()
            if img_model is not None:
                featured_image_id = img_model.id
            if pdf_model is not None:
                pdf_attachment_id = pdf_model.id

            for attempt in range(2):
                notice = Notice(
                    title=payload.title,
                    slug=generate_unique_slug(payload.title, suffix_length=6 + attempt * 4),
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
                try:
                    self.db.add(notice)
                    self.db.commit()
                    created = self.notice_repo.get_by_id(notice.id)
                    public_notice_cache.invalidate()
                    return NoticeAdminResponse.model_validate(created)
                except IntegrityError as exc:
                    self.db.rollback()
                    if attempt == 0 and "slug" in str(exc).lower():
                        # Re-add flushed media models on retry after rollback
                        if img_model is not None:
                            img_model = self.media_service.build_media_model(stored_img, admin)  # type: ignore[arg-type]
                            self.db.add(img_model)
                        if pdf_model is not None:
                            pdf_model = self.media_service.build_media_model(stored_pdf, admin)  # type: ignore[arg-type]
                            self.db.add(pdf_model)
                        if img_model is not None or pdf_model is not None:
                            self.db.flush()
                        if img_model is not None:
                            featured_image_id = img_model.id
                        if pdf_model is not None:
                            pdf_attachment_id = pdf_model.id
                        continue
                    raise ConflictError("Notice could not be created due to a data conflict") from exc
            raise ConflictError("Unable to generate a unique notice slug")
        except Exception as exc:
            self.db.rollback()
            if stored_files:
                failed = cleanup_stored_objects(stored_files)
                _raise_if_cleanup_failed(failed, exc)
            raise

    async def create_notice(
        self,
        payload: NoticeCreatePayload,
        admin: Admin,
        featured_image_file: Optional[UploadFile] = None,
        pdf_attachment_file: Optional[UploadFile] = None,
    ) -> NoticeAdminResponse:
        prepared_img = (
            await read_and_precheck_upload(featured_image_file, expected_type=MediaType.IMAGE)
            if featured_image_file and featured_image_file.filename
            else None
        )
        prepared_pdf = (
            await read_and_precheck_upload(pdf_attachment_file, expected_type=MediaType.PDF)
            if pdf_attachment_file and pdf_attachment_file.filename
            else None
        )
        return self.create_notice_sync(payload, admin, prepared_img, prepared_pdf)

    def update_notice_sync(
        self,
        notice_id: uuid.UUID,
        payload: NoticeUpdatePayload,
        admin: Admin,
        prepared_image: Optional[PreparedUploadBytes] = None,
        prepared_pdf: Optional[PreparedUploadBytes] = None,
    ) -> NoticeAdminResponse:
        """Atomically validate, store files, and commit notice + media changes in ONE transaction.

        No ORM attribute is mutated until all non-file validations and file writes succeed.
        """
        notice = self.notice_repo.get_by_id(notice_id)
        if not notice:
            raise NotFoundError("Notice not found")

        # 1. Compute candidate values without mutating the ORM-attached notice
        new_category_id = notice.category_id
        if payload.category_id is not None:
            self._validate_category(payload.category_id)
            new_category_id = payload.category_id

        new_title = payload.title.strip() if payload.title is not None else notice.title
        new_description = payload.description.strip() if payload.description is not None else notice.description
        if payload.remove_video_url:
            new_video_url = None
        elif payload.video_url is not None:
            new_video_url = payload.video_url
        else:
            new_video_url = notice.video_url

        new_is_pinned = payload.is_pinned if payload.is_pinned is not None else notice.is_pinned
        new_is_featured = payload.is_featured if payload.is_featured is not None else notice.is_featured

        new_featured_image_id = notice.featured_image_id
        if payload.remove_featured_image:
            new_featured_image_id = None
        elif payload.featured_image_id is not None:
            new_featured_image_id = self._validate_media_reference(payload.featured_image_id, MediaType.IMAGE)

        new_pdf_attachment_id = notice.pdf_attachment_id
        if payload.remove_pdf_attachment:
            new_pdf_attachment_id = None
        elif payload.pdf_attachment_id is not None:
            new_pdf_attachment_id = self._validate_media_reference(payload.pdf_attachment_id, MediaType.PDF)

        now = utc_now()
        transitioning_to_published = self._validate_update_status_transition(notice.status, payload.status)
        new_status = payload.status if payload.status is not None else notice.status

        new_published_at = ensure_utc(payload.published_at) if payload.published_at is not None else ensure_utc(notice.published_at)
        if transitioning_to_published and new_published_at is None:
            new_published_at = now

        new_duration_days = notice.visibility_duration_days
        new_expires_at = ensure_utc(notice.expires_at)

        if payload.no_expiry:
            new_duration_days = None
            new_expires_at = None
        elif payload.expires_at is not None:
            new_expires_at = ensure_utc(payload.expires_at)
            new_duration_days = payload.visibility_duration_days
        elif payload.visibility_duration_days is not None:
            new_duration_days = payload.visibility_duration_days
            anchor = new_published_at
            if anchor is None and new_status == NoticeStatus.PUBLISHED:
                anchor = now
                new_published_at = anchor
            new_expires_at = (anchor + timedelta(days=payload.visibility_duration_days)) if anchor is not None else None
        elif (
            new_status == NoticeStatus.PUBLISHED
            and new_duration_days is not None
            and (new_expires_at is None or new_expires_at <= now)
        ):
            anchor = new_published_at or now
            new_published_at = anchor
            new_expires_at = anchor + timedelta(days=new_duration_days)

        if new_published_at and new_expires_at and new_expires_at <= new_published_at:
            raise ValidationError("Expiry date must be after the publication date")
        if transitioning_to_published and new_expires_at is not None and new_expires_at <= now:
            raise ValidationError(
                "Cannot publish a notice whose expiry date is in the past; provide a new duration, future expires_at, or no_expiry=true"
            )

        # 2. Validate & write uploaded files BEFORE mutating any ORM object or committing
        stored_files: List[StoredFileResult] = []
        stored_img: Optional[StoredFileResult] = None
        stored_pdf: Optional[StoredFileResult] = None
        try:
            if prepared_image is not None:
                stored_img = validate_and_persist_prepared(prepared_image)
                stored_files.append(stored_img)
            if prepared_pdf is not None:
                stored_pdf = validate_and_persist_prepared(prepared_pdf)
                stored_files.append(stored_pdf)

            # 3. Single atomic DB transaction for new Media rows + Notice update
            if stored_img is not None:
                img_model = self.media_service.build_media_model(stored_img, admin)
                self.db.add(img_model)
                self.db.flush()
                new_featured_image_id = img_model.id

            if stored_pdf is not None:
                pdf_model = self.media_service.build_media_model(stored_pdf, admin)
                self.db.add(pdf_model)
                self.db.flush()
                new_pdf_attachment_id = pdf_model.id

            notice.category_id = new_category_id
            notice.title = new_title
            notice.description = new_description
            notice.video_url = new_video_url
            notice.is_pinned = new_is_pinned
            notice.is_featured = new_is_featured
            notice.featured_image_id = new_featured_image_id
            notice.pdf_attachment_id = new_pdf_attachment_id
            notice.status = new_status
            notice.published_at = new_published_at
            notice.visibility_duration_days = new_duration_days
            notice.expires_at = new_expires_at
            notice.updated_by_id = admin.id

            self.db.add(notice)
            try:
                self.db.commit()
            except IntegrityError as exc:
                raise ConflictError("Notice could not be updated due to a data conflict") from exc

            updated = self.notice_repo.get_by_id(notice.id)
            public_notice_cache.invalidate()
            return NoticeAdminResponse.model_validate(updated)
        except Exception as exc:
            self.db.rollback()
            if stored_files:
                failed = cleanup_stored_objects(stored_files)
                _raise_if_cleanup_failed(failed, exc)
            raise

    async def update_notice(
        self,
        notice_id: uuid.UUID,
        payload: NoticeUpdatePayload,
        admin: Admin,
        featured_image_file: Optional[UploadFile] = None,
        pdf_attachment_file: Optional[UploadFile] = None,
    ) -> NoticeAdminResponse:
        prepared_img = (
            await read_and_precheck_upload(featured_image_file, expected_type=MediaType.IMAGE)
            if featured_image_file and featured_image_file.filename
            else None
        )
        prepared_pdf = (
            await read_and_precheck_upload(pdf_attachment_file, expected_type=MediaType.PDF)
            if pdf_attachment_file and pdf_attachment_file.filename
            else None
        )
        return self.update_notice_sync(notice_id, payload, admin, prepared_img, prepared_pdf)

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
        public_notice_cache.invalidate()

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
        public_notice_cache.invalidate()
        return NoticeAdminResponse.model_validate(updated)

    def archive_notice(self, notice_id: uuid.UUID, admin: Admin) -> NoticeAdminResponse:
        notice = self.notice_repo.get_by_id(notice_id)
        if not notice:
            raise NotFoundError("Notice not found")
        notice.status = NoticeStatus.ARCHIVED
        notice.updated_by_id = admin.id
        updated = self.notice_repo.update(notice)
        public_notice_cache.invalidate()
        return NoticeAdminResponse.model_validate(updated)

    def process_expired_notices(self, now: Optional[datetime] = None) -> int:
        """Transition all overdue PUBLISHED notices to EXPIRED."""
        count = self.notice_repo.expire_overdue_notices(now=now)
        if count > 0:
            public_notice_cache.invalidate()
        return count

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
