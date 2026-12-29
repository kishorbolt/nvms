"""Notice Board Pydantic schemas with visibility duration and IST display fields."""

from datetime import datetime
from typing import List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator

from app.models.notice import NoticeStatus
from app.schemas.category import NoticeCategoryResponse
from app.schemas.media import MediaResponse
from app.utils.datetime_utils import (
    ensure_utc,
    format_ist_human,
    format_ist_iso,
    get_display_timezone_name,
    utc_now,
)

PRESET_VISIBILITY_DAYS: List[int] = [1, 3, 7, 15, 30, 60]


def _validate_http_url(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
        raise ValueError("Video URL must start with http:// or https://")
    if len(cleaned) > 1000:
        raise ValueError("Video URL cannot exceed 1000 characters")
    return cleaned


class NoticeBase(BaseModel):
    """Shared notice attributes."""

    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=10, max_length=20000)
    category_id: uuid.UUID
    video_url: Optional[str] = Field(default=None, max_length=1000)
    published_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    visibility_duration_days: Optional[int] = Field(default=None, ge=1, le=3650)
    no_expiry: bool = False
    is_pinned: bool = False
    is_featured: bool = False

    @field_validator("title", "description", mode="before")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value

    @field_validator("video_url", mode="before")
    @classmethod
    def validate_video_url(cls, value: Optional[str]) -> Optional[str]:
        return _validate_http_url(value)

    @field_validator("published_at", "expires_at", mode="after")
    @classmethod
    def normalize_utc_dates(cls, value: Optional[datetime]) -> Optional[datetime]:
        return ensure_utc(value)

    @model_validator(mode="after")
    def validate_dates(self) -> "NoticeBase":
        if self.no_expiry and (self.expires_at is not None or self.visibility_duration_days is not None):
            raise ValueError("Cannot set expires_at or visibility_duration_days when no_expiry is true")
        if self.published_at and self.expires_at and self.expires_at <= self.published_at:
            raise ValueError("Expiry date must be after the publication date")
        return self


class NoticeCreatePayload(NoticeBase):
    """Payload used when creating a notice."""

    status: NoticeStatus = NoticeStatus.DRAFT
    featured_image_id: Optional[uuid.UUID] = None
    pdf_attachment_id: Optional[uuid.UUID] = None


class NoticeUpdatePayload(BaseModel):
    """Payload used when updating an existing notice."""

    title: Optional[str] = Field(default=None, min_length=3, max_length=255)
    description: Optional[str] = Field(default=None, min_length=10, max_length=20000)
    category_id: Optional[uuid.UUID] = None
    video_url: Optional[str] = Field(default=None, max_length=1000)
    published_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    visibility_duration_days: Optional[int] = Field(default=None, ge=1, le=3650)
    no_expiry: bool = False
    status: Optional[NoticeStatus] = None
    is_pinned: Optional[bool] = None
    is_featured: Optional[bool] = None
    featured_image_id: Optional[uuid.UUID] = None
    pdf_attachment_id: Optional[uuid.UUID] = None
    remove_featured_image: bool = False
    remove_pdf_attachment: bool = False
    remove_video_url: bool = False

    @field_validator("title", "description", mode="before")
    @classmethod
    def strip_text(cls, value: Optional[str]) -> Optional[str]:
        return value.strip() if isinstance(value, str) else value

    @field_validator("video_url", mode="before")
    @classmethod
    def validate_video_url(cls, value: Optional[str]) -> Optional[str]:
        return _validate_http_url(value)

    @field_validator("published_at", "expires_at", mode="after")
    @classmethod
    def normalize_utc_dates(cls, value: Optional[datetime]) -> Optional[datetime]:
        return ensure_utc(value)

    @model_validator(mode="after")
    def validate_update_expiry(self) -> "NoticeUpdatePayload":
        if self.no_expiry and (self.expires_at is not None or self.visibility_duration_days is not None):
            raise ValueError("Cannot set expires_at or visibility_duration_days when no_expiry is true")
        if self.published_at and self.expires_at and self.expires_at <= self.published_at:
            raise ValueError("Expiry date must be after the publication date")
        return self


class NoticeRepublishPayload(BaseModel):
    """Optional payload when publishing or republishing/extending an expired notice."""

    visibility_duration_days: Optional[int] = Field(default=None, ge=1, le=3650)
    expires_at: Optional[datetime] = None
    no_expiry: bool = False

    @field_validator("expires_at", mode="after")
    @classmethod
    def normalize_utc_expiry(cls, value: Optional[datetime]) -> Optional[datetime]:
        return ensure_utc(value)

    @model_validator(mode="after")
    def validate_republish_options(self) -> "NoticeRepublishPayload":
        if self.no_expiry and (self.expires_at is not None or self.visibility_duration_days is not None):
            raise ValueError("Cannot set expires_at or visibility_duration_days when no_expiry is true")
        return self


class VisibilityOptionItem(BaseModel):
    """Represents a supported visibility duration preset."""

    label: str
    days: Optional[int]
    mode: str


class VisibilityOptionsResponse(BaseModel):
    """Supported visibility duration presets and display timezone metadata."""

    display_timezone: str = Field(default_factory=get_display_timezone_name)
    presets: List[VisibilityOptionItem]


class ExpirySweepResponse(BaseModel):
    """Result returned after running an expiry check sweep."""

    expired_count: int
    processed_at: datetime
    processed_at_ist: Optional[str]


class NoticePublicResponse(BaseModel):
    """Public notice representation (excludes internal admin metadata)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    slug: str
    description: str
    category: NoticeCategoryResponse
    featured_image: Optional[MediaResponse] = None
    pdf_attachment: Optional[MediaResponse] = None
    video_url: Optional[str] = None
    published_at: Optional[datetime] = None
    visibility_duration_days: Optional[int] = None
    expires_at: Optional[datetime] = None
    is_pinned: bool
    is_featured: bool
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def display_timezone(self) -> str:
        return get_display_timezone_name()

    @computed_field
    @property
    def published_at_ist(self) -> Optional[str]:
        return format_ist_iso(self.published_at)

    @computed_field
    @property
    def expires_at_ist(self) -> Optional[str]:
        return format_ist_iso(self.expires_at)

    @computed_field
    @property
    def published_at_display(self) -> Optional[str]:
        return format_ist_human(self.published_at)

    @computed_field
    @property
    def expires_at_display(self) -> Optional[str]:
        return format_ist_human(self.expires_at)


class NoticeAdminResponse(NoticePublicResponse):
    """Full notice representation for authenticated administrators."""

    status: NoticeStatus
    created_by_id: Optional[uuid.UUID] = None
    updated_by_id: Optional[uuid.UUID] = None

    @computed_field
    @property
    def is_expired(self) -> bool:
        if self.status == NoticeStatus.EXPIRED:
            return True
        if self.expires_at is not None:
            exp_utc = ensure_utc(self.expires_at)
            if exp_utc is not None and exp_utc <= utc_now():
                return True
        return False
