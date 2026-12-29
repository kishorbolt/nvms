"""Repository for Admin and RevokedToken database operations."""

from datetime import datetime, timezone
from typing import Optional
import uuid

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.models.admin import Admin
from app.models.revoked_token import RevokedToken


class AdminRepository:
    """Encapsulates database queries for administrator accounts and token revocation."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, admin_id: uuid.UUID) -> Optional[Admin]:
        return self.db.get(Admin, admin_id)

    def get_by_identifier(self, identifier: str) -> Optional[Admin]:
        cleaned = identifier.strip()
        stmt = select(Admin).where(
            or_(Admin.username == cleaned, Admin.email == cleaned.lower())
        )
        return self.db.scalar(stmt)

    def create(
        self,
        email: str,
        username: str,
        full_name: str,
        password_hash: str,
        role: str = "ADMIN",
    ) -> Admin:
        admin = Admin(
            email=email.strip().lower(),
            username=username.strip(),
            full_name=full_name.strip(),
            password_hash=password_hash,
            role=role,
            is_active=True,
        )
        self.db.add(admin)
        self.db.commit()
        self.db.refresh(admin)
        return admin

    def update_last_login(self, admin: Admin) -> Admin:
        admin.last_login_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(admin)
        return admin

    def update_password(self, admin: Admin, password_hash: str, bump_token_version: bool = True) -> Admin:
        admin.password_hash = password_hash
        if bump_token_version:
            admin.token_version = int(admin.token_version or 1) + 1
        self.db.commit()
        self.db.refresh(admin)
        return admin

    def is_token_revoked(self, jti: str) -> bool:
        stmt = select(RevokedToken.id).where(RevokedToken.jti == jti)
        return self.db.scalar(stmt) is not None

    def revoke_token(self, jti: str, expires_at: datetime) -> None:
        if not self.is_token_revoked(jti):
            self.db.add(RevokedToken(jti=jti, expires_at=expires_at))
            self.db.commit()

    def purge_expired_revoked_tokens(self, commit: bool = True) -> int:
        now = datetime.now(timezone.utc)
        stmt = delete(RevokedToken).where(RevokedToken.expires_at < now)
        result = self.db.execute(stmt)
        if commit:
            self.db.commit()
        return result.rowcount or 0
