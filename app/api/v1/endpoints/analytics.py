"""Traffic analytics endpoints: hourly charts, heatmaps, and per-camera stats."""

from datetime import date, timedelta, timezone, datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.analytics import (
    CameraStatsResponse,
    HeatmapResponse,
    HourlyStatsResponse,
)
from app.services.analytics_service import (
    get_camera_stats,
    get_heatmap_data,
    get_hourly_stats,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/hourly", response_model=HourlyStatsResponse)
def hourly_traffic(
    target_date: Optional[date] = Query(default=None),
    camera_key: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return 24-hour vehicle traffic breakdown for a UTC date."""
    resolved_date = target_date or datetime.now(timezone.utc).date()
    return get_hourly_stats(db=db, target_date=resolved_date, camera_key=camera_key)


@router.get("/heatmap", response_model=HeatmapResponse)
def traffic_heatmap(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    camera_key: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return weekday x hour traffic heatmap for a date range (max 90 days)."""
    today = datetime.now(timezone.utc).date()
    resolved_end = end_date or today
    resolved_start = start_date or (resolved_end - timedelta(days=6))
    return get_heatmap_data(
        db=db,
        start_date=resolved_start,
        end_date=resolved_end,
        camera_key=camera_key,
    )


@router.get("/cameras/{camera_key}", response_model=CameraStatsResponse)
def camera_statistics(
    camera_key: str,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return per-camera vehicle counts and threshold status."""
    return get_camera_stats(db=db, camera_key=camera_key)
