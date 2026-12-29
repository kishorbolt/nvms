"""Protected administrator authentication endpoints."""

from typing import Dict, Tuple

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import db_session_dep, get_current_admin, get_current_admin_with_claims
from app.core.config import get_settings
from app.core.rate_limiter import login_rate_limiter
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


def _client_key(request: Request) -> str:
    """Return trusted client IP without trusting spoofable X-Forwarded-For from direct clients."""
    peer_ip = request.client.host if request.client else "unknown"
    trusted_proxies = {ip.strip() for ip in get_settings().TRUSTED_PROXY_IPS if ip.strip()}
    if peer_ip in trusted_proxies:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return peer_ip


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Administrator login",
)
def login_admin(
    payload: AdminLoginRequest,
    request: Request,
    db: Session = db_session_dep,
) -> TokenResponse:
    """Authenticate an administrator and issue a JWT access token."""
    settings = get_settings()
    login_rate_limiter.max_attempts = settings.LOGIN_RATE_LIMIT_MAX_ATTEMPTS
    login_rate_limiter.window_seconds = settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
    client_ip = _client_key(request)
    rate_key = f"login:{client_ip}"
    allowed, retry_after = login_rate_limiter.check_and_record(rate_key)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    service = AuthService(db)
    response = service.authenticate(payload)
    login_rate_limiter.reset(rate_key)
    return response


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Revoke current administrator token",
)
def logout_admin(
    admin_and_claims: Tuple[Admin, Dict] = Depends(get_current_admin_with_claims),
    db: Session = db_session_dep,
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
    admin_and_claims: Tuple[Admin, Dict] = Depends(get_current_admin_with_claims),
    db: Session = db_session_dep,
) -> MessageResponse:
    """Update the authenticated administrator's password and revoke the current token."""
    current_admin, claims = admin_and_claims
    service = AuthService(db)
    service.change_password(
        admin=current_admin,
        current_password=payload.current_password,
        new_password=payload.new_password,
        current_claims=claims,
    )
    return MessageResponse(message="Password updated successfully. Please sign in again.")
