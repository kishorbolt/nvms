"""Administrator authentication and session management service."""

from datetime import datetime, timezone
from typing import Dict, Optional
import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, PermissionDeniedError, ValidationError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models.admin import Admin
from app.repositories.admin_repository import AdminRepository
from app.schemas.auth import AdminLoginRequest, AdminProfileResponse, TokenResponse


class AuthService:
    """Handles administrator authentication, token validation, and logout revocation."""

    def __init__(self, db: Session) -> None:
        self.repo = AdminRepository(db)

    def authenticate(self, payload: AdminLoginRequest) -> TokenResponse:
        admin = self.repo.get_by_identifier(payload.identifier)
        if not admin or not verify_password(payload.password, admin.password_hash):
            raise AuthenticationError("Invalid username/email or password")

        if not admin.is_active:
            raise PermissionDeniedError("Administrator account is inactive")

        token_data = create_access_token(
            subject=str(admin.id),
            additional_claims={
                "role": admin.role,
                "username": admin.username,
                "tv": int(admin.token_version or 1),
            },
        )
        updated_admin = self.repo.update_last_login(admin)

        return TokenResponse(
            access_token=token_data["access_token"],
            token_type="bearer",
            expires_in=token_data["expires_in"],
            admin=AdminProfileResponse.model_validate(updated_admin),
        )

    def get_admin_from_token(self, token: str) -> tuple[Admin, Dict]:
        try:
            claims = decode_access_token(token)
        except ValueError as exc:
            raise AuthenticationError("Invalid or expired authentication token") from exc

        jti = claims["jti"]
        if self.repo.is_token_revoked(jti):
            raise AuthenticationError("Authentication token has been revoked")

        try:
            admin_id = uuid.UUID(claims["sub"])
        except ValueError as exc:
            raise AuthenticationError("Malformed authentication token subject") from exc

        admin = self.repo.get_by_id(admin_id)
        if not admin:
            raise AuthenticationError("Administrator account no longer exists")
        if not admin.is_active:
            raise PermissionDeniedError("Administrator account is inactive")

        token_version = claims.get("tv")
        if token_version is None or int(token_version) != int(admin.token_version or 1):
            raise AuthenticationError("Authentication token is no longer valid; please sign in again")

        return admin, claims

    def logout(self, claims: Dict) -> None:
        jti = claims["jti"]
        exp_ts = claims.get("exp")
        expires_at = (
            datetime.fromtimestamp(exp_ts, tz=timezone.utc)
            if isinstance(exp_ts, (int, float))
            else datetime.now(timezone.utc)
        )
        self.repo.revoke_token(jti=jti, expires_at=expires_at)

    def change_password(
        self,
        admin: Admin,
        current_password: str,
        new_password: str,
        current_claims: Optional[Dict] = None,
    ) -> None:
        if not verify_password(current_password, admin.password_hash):
            raise AuthenticationError("Current password is incorrect")
        if new_password == current_password:
            raise ValidationError("New password must be different from the current password")
        new_hash = hash_password(new_password)
        # Bumping token_version immediately invalidates ALL tokens across all devices
        self.repo.update_password(admin, new_hash, bump_token_version=True)
        # Also revoke current jti for defense in depth
        if current_claims is not None:
            self.logout(current_claims)
