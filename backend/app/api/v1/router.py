"""API v1 root router combining public and protected admin routes."""

from fastapi import APIRouter

from app.api.v1.admin import auth as admin_auth
from app.api.v1.admin import dashboard as admin_dashboard
from app.api.v1.admin import media as admin_media
from app.api.v1.admin import notices as admin_notices
from app.api.v1.public import notices as public_notices
from app.api.v1.public import portfolio as public_portfolio

api_v1_router = APIRouter()

# Public endpoints (no authentication required)
api_v1_router.include_router(public_notices.router, prefix="/public")
api_v1_router.include_router(public_portfolio.router, prefix="/public")

# Administrator endpoints (protected via JWT)
api_v1_router.include_router(admin_auth.router, prefix="/admin")
api_v1_router.include_router(admin_notices.router, prefix="/admin")
api_v1_router.include_router(admin_media.router, prefix="/admin")
api_v1_router.include_router(admin_dashboard.router, prefix="/admin")
