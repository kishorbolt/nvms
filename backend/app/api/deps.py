"""Shared FastAPI dependencies for database sessions and administrator auth."""

import inspect
from typing import Any, Dict, Tuple

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError
from app.database.session import get_db
from app.models.admin import Admin
from app.services.auth_service import AuthService

bearer_scheme = HTTPBearer(auto_error=False)

# Shared DB dependency with scope="function" (closes session before response send)
# and max_concurrency bounded to the configured pool capacity when supported by FastAPI.
_settings = get_settings()
_db_concurrency_limit = max(1, _settings.DB_POOL_SIZE + _settings.DB_MAX_OVERFLOW)
_depends_params = inspect.signature(Depends).parameters
_db_dep_kwargs: Dict[str, Any] = {}
if "scope" in _depends_params:
    _db_dep_kwargs["scope"] = "function"
if "max_concurrency" in _depends_params:
    _db_dep_kwargs["max_concurrency"] = _db_concurrency_limit
db_session_dep = Depends(get_db, **_db_dep_kwargs)


def get_current_admin_with_claims(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = db_session_dep,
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
