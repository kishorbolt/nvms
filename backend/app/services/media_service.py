"""Media upload and management service."""

from typing import Optional
import uuid

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.admin import Admin
from app.models.media import Media, MediaType
from app.repositories.media_repository import MediaRepository
from app.schemas.common import PaginatedResponse
from app.schemas.media import MediaResponse
from app.services.storage_service import get_storage_provider, validate_and_store_upload
from app.utils.pagination import build_pagination_meta


class MediaService:
    """Coordinates file validation, storage persistence, and media DB records."""

    def __init__(self, db: Session) -> None:
        self.repo = MediaRepository(db)

    async def upload_media(
        self,
        upload: UploadFile,
        admin: Admin,
        expected_type: Optional[MediaType] = None,
    ) -> Media:
        stored = await validate_and_store_upload(upload, expected_type=expected_type)
        media = Media(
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
        return self.repo.create(media)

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
        storage_key = media.storage_key
        provider_name = media.storage_provider
        self.repo.delete(media)
        if provider_name == "local":
            get_storage_provider().delete_file(storage_key)
