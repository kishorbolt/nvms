"""Protected administrator authentication endpoints."""

from typing import Dict, Tuple

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, get_current_admin_with_claims
from app.database.session import get_db
from app.models.admin import Admin
from app.schemas.auth import (
    AdminLoginRequest,
    AdminPasswordChangeRequest,
    AdminProfileResponse,
    TokenResponse,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Admin Authentication"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Administrator login",
)
def login_admin(
    payload: AdminLoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate an administrator and issue a JWT access token."""
    service = AuthService(db)
    return service.authenticate(payload)


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Revoke current administrator token",
)
def logout_admin(
    admin_and_claims: Tuple[Admin, Dict] = Depends(get_current_admin_with_claims),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Revoke the active JWT token server-side."""
    _, claims = admin_and_claims
    service = AuthService(db)
    service.logout(claims)
    return MessageResponse(message="Logged out successfully")


@router.get(
    "/me",
    response_model=AdminProfileResponse,
    summary="Get current authenticated administrator profile",
)
def get_current_admin_profile(
    current_admin: Admin = Depends(get_current_admin),
) -> AdminProfileResponse:
    """Return profile details for the authenticated administrator."""
    return AdminProfileResponse.model_validate(current_admin)


@router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change current administrator password",
)
def change_admin_password(
    payload: AdminPasswordChangeRequest,
    current_admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Update the authenticated administrator's password."""
    service = AuthService(db)
    service.change_password(
        admin=current_admin,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )
    return MessageResponse(message="Password updated successfully")
