"""Protected administrator dashboard endpoint."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.database.session import get_db
from app.models.admin import Admin
from app.schemas.dashboard import DashboardSummaryResponse
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Admin Dashboard"])


@router.get(
    "",
    response_model=DashboardSummaryResponse,
    summary="Get administrator dashboard statistics",
)
def get_dashboard_summary(
    recent_limit: int = Query(default=5, ge=1, le=20),
    _: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    """Return notice counts, media counts, category breakdown, and recent notices."""
    service = DashboardService(db)
    return service.get_summary(recent_limit=recent_limit)
