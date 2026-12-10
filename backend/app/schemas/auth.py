"""Authentication and administrator Pydantic schemas."""

from datetime import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class AdminLoginRequest(BaseModel):
    """Credentials payload for administrator login."""

    identifier: str = Field(
        ...,
        min_length=3,
        max_length=255,
        description="Administrator username or email address.",
    )
    password: str = Field(..., min_length=6, max_length=128)


class AdminProfileResponse(BaseModel):
    """Publicly safe administrator profile representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    username: str
    full_name: str
    role: str
    is_active: bool
    last_login_at: Optional[datetime] = None
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT access token response returned upon successful login."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    admin: AdminProfileResponse


class AdminPasswordChangeRequest(BaseModel):
    """Password change request for authenticated administrators."""

    current_password: str = Field(..., min_length=6, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)
