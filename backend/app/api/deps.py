"""Shared FastAPI dependencies for database sessions and administrator auth."""

from typing import Dict, Tuple

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError
from app.database.session import get_db
from app.models.admin import Admin
from app.services.auth_service import AuthService

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_admin_with_claims(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Tuple[Admin, Dict]:
    """Validate Bearer JWT token and return the active Admin and token claims."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError("Authentication credentials were not provided")
    auth_service = AuthService(db)
    return auth_service.get_admin_from_token(credentials.credentials)


def get_current_admin(
    admin_and_claims: Tuple[Admin, Dict] = Depends(get_current_admin_with_claims),
) -> Admin:
    """Return the authenticated active Admin user."""
    return admin_and_claims[0]
