"""Threshold alert endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_operator_or_admin
from app.models.user import User
from app.schemas.alert import AlertListResponse, AlertResponse
from app.services.alert_service import acknowledge_alert, list_alerts

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=AlertListResponse)
def get_alerts(
    unacknowledged_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """List per-camera hourly threshold alerts."""
    alerts = list_alerts(db, unacknowledged_only=unacknowledged_only)
    return AlertListResponse(alerts=alerts, total=len(alerts))


@router.post("/{alert_id}/acknowledge", response_model=AlertResponse)
def ack_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    """Mark a threshold alert as acknowledged."""
    return acknowledge_alert(db, alert_id)
