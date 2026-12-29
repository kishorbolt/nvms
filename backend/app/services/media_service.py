"""Media upload and management service with explicit orphan-cleanup reporting."""

import logging
from typing import List, Optional
import uuid

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.exceptions import AppException, ConflictError, NotFoundError
from app.models.admin import Admin
from app.models.media import Media, MediaType
from app.repositories.media_repository import MediaRepository
from app.schemas.common import PaginatedResponse
from app.schemas.media import MediaResponse
from app.services.storage_service import (
    PreparedUploadBytes,
    StoredFileResult,
    get_storage_provider,
    read_and_precheck_upload,
    validate_and_persist_prepared,
)
from app.utils.pagination import build_pagination_meta

logger = logging.getLogger(__name__)


def cleanup_stored_objects(stored_files: List[StoredFileResult]) -> List[str]:
    """Best-effort deletion of stored files after a DB rollback; returns failed keys."""
    failed_keys: List[str] = []
    for item in stored_files:
        try:
            provider = get_storage_provider(item.storage_provider)
            provider.delete_file(item.storage_key)
        except Exception as exc:
            failed_keys.append(item.storage_key)
            logger.critical(
                "ORPHANED MEDIA CLEANUP FAILED: provider=%s storage_key=%s error=%s",
                item.storage_provider,
                item.storage_key,
                exc,
            )
    return failed_keys


class MediaService:
    """Coordinates file validation, storage persistence, and media DB records."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = MediaRepository(db)

    def build_media_model(self, stored: StoredFileResult, admin: Admin) -> Media:
        return Media(
            original_filename=stored.original_filename,
            stored_filename=stored.stored_filename,
            mime_type=stored.mime_type,
            file_size=stored.file_size,
            media_type=stored.media_type,
            storage_provider=stored.storage_provider,
            storage_key=stored.storage_key,
            public_url=stored.public_url,
            width=stored.width,
            height=stored.height,
            uploaded_by_id=admin.id,
        )

    def persist_media_from_prepared(self, prepared: PreparedUploadBytes, admin: Admin) -> Media:
        """Persist validated bytes to storage and commit DB record; cleans up file on DB failure."""
        stored = validate_and_persist_prepared(prepared)
        media = self.build_media_model(stored, admin)
        try:
            return self.repo.create(media)
        except Exception as exc:
            self.db.rollback()
            failed = cleanup_stored_objects([stored])
            if failed:
                raise AppException(
                    status_code=500,
                    detail=(
                        f"Media database save failed and storage cleanup failed for: "
                        f"{', '.join(failed)}. Manual cleanup required."
                    ),
                    code="MEDIA_ORPHAN_CLEANUP_FAILED",
                ) from exc
            raise

    async def upload_media(
        self,
        upload: UploadFile,
        admin: Admin,
        expected_type: Optional[MediaType] = None,
    ) -> Media:
        prepared = await read_and_precheck_upload(upload, expected_type=expected_type)
        return self.persist_media_from_prepared(prepared, admin=admin)

    def get_media(self, media_id: uuid.UUID) -> Media:
        media = self.repo.get_by_id(media_id)
        if not media:
            raise NotFoundError("Media asset not found")
        return media

    def list_media(
        self,
        page: int = 1,
        page_size: int = 20,
        media_type: Optional[MediaType] = None,
        search: Optional[str] = None,
    ) -> PaginatedResponse[MediaResponse]:
        items, total = self.repo.list_paginated(
            page=page,
            page_size=page_size,
            media_type=media_type,
            search=search,
        )
        return PaginatedResponse(
            items=[MediaResponse.model_validate(item) for item in items],
            meta=build_pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    def delete_media(self, media_id: uuid.UUID) -> None:
        media = self.get_media(media_id)
        gallery_refs = self.repo.count_gallery_references(media.id)
        if gallery_refs > 0:
            raise ConflictError(
                f"Cannot delete media asset referenced by {gallery_refs} gallery item(s)"
            )
        storage_key = media.storage_key
        provider_name = media.storage_provider
        self.repo.delete(media)
        try:
            get_storage_provider(provider_name).delete_file(storage_key)
        except Exception as exc:
            logger.critical(
                "STORAGE DELETE FAILED AFTER DB REMOVAL: media_id=%s provider=%s storage_key=%s error=%s",
                media_id,
                provider_name,
                storage_key,
                exc,
            )
            raise AppException(
                status_code=500,
                detail=(
                    f"Media metadata was deleted, but deleting stored file '{storage_key}' "
                    f"from provider '{provider_name}' failed. Manual cleanup required."
                ),
                code="STORAGE_DELETE_FAILED",
            ) from exc
