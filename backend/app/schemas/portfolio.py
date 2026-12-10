"""School profile and gallery Pydantic schemas for future CMS support."""

from datetime import datetime
from typing import Any, Dict, Optional
import uuid

from pydantic import BaseModel, ConfigDict

from app.schemas.media import MediaResponse


class SchoolProfileResponse(BaseModel):
    """School profile representation for portfolio CMS."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    school_name: str
    tagline: Optional[str] = None
    location: Optional[str] = None
    introduction: Optional[str] = None
    vision: Optional[str] = None
    mission: Optional[str] = None
    principal_name: Optional[str] = None
    principal_message: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    office_hours: Optional[str] = None
    social_links: Optional[Dict[str, Any]] = None
    cms_sections: Optional[Dict[str, Any]] = None
    updated_at: datetime


class GalleryItemResponse(BaseModel):
    """Gallery photograph representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: Optional[str] = None
    category: str
    display_order: int
    is_published: bool
    media: MediaResponse
    created_at: datetime
