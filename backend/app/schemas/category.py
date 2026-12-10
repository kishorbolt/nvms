"""Notice category Pydantic schemas."""

from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict


class NoticeCategoryResponse(BaseModel):
    """Notice category representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    description: Optional[str] = None
    display_order: int
    is_active: bool


class NoticeCategoryPublicResponse(NoticeCategoryResponse):
    """Public notice category with count of active published notices."""

    published_notice_count: int = 0
