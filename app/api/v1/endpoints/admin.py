"""Administrator-only system statistics and privacy retention endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_admin
from app.models.user import User
from app.schemas.analytics import AdminStatsResponse
from app.services.analytics_service import get_admin_stats
from app.services.retention_service import purge_all_plates, purge_expired_plates

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/stats", response_model=AdminStatsResponse)
def admin_system_stats(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Return system-wide metrics (admin only)."""
    return get_admin_stats(db)


@router.post("/retention/purge-expired")
def admin_purge_expired_plates(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Purge optional license-plate text whose retention window has expired."""
    purged = purge_expired_plates(db)
    return {"purged_count": purged}


@router.post("/retention/purge-all")
def admin_purge_all_plates(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Immediately delete all stored optional license-plate text."""
    purged = purge_all_plates(db)
    return {"purged_count": purged}
