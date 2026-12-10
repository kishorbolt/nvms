"""Media asset Pydantic schemas."""

from datetime import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict

from app.models.media import MediaType


class MediaResponse(BaseModel):
    """Uploaded media metadata and access URL."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    original_filename: str
    mime_type: str
    file_size: int
    media_type: MediaType
    storage_provider: str
    public_url: str
    width: Optional[int] = None
    height: Optional[int] = None
    created_at: datetime
