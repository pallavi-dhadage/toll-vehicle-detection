"""Traffic analytics, hourly charts, heatmaps, and admin statistics."""

from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from typing import Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.alert import ThresholdAlert
from app.models.camera import Camera
from app.models.detection import DetectionRecord
from app.models.user import User
from app.schemas.analytics import (
    AdminStatsResponse,
    CameraStatsResponse,
    HeatmapCell,
    HeatmapResponse,
    HourlyStatsResponse,
    HourlyTrafficPoint,
)

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def get_hourly_stats(
    db: Session,
    target_date: date,
    camera_key: Optional[str] = None,
) -> HourlyStatsResponse:
    """Aggregate vehicle detections by hour (0..23) for a given UTC date."""
    start_dt = datetime.combine(target_date, time.min, tzinfo=timezone.utc)
    end_dt = start_dt + timedelta(days=1)

    query = db.query(DetectionRecord).filter(
        DetectionRecord.detected_at >= start_dt,
        DetectionRecord.detected_at < end_dt,
    )
    if camera_key:
        query = query.filter(DetectionRecord.camera_key == camera_key)

    records = query.all()
    buckets: Dict[int, Dict[str, int]] = {h: defaultdict(int) for h in range(24)}
    for rec in records:
        hr = rec.detected_at.astimezone(timezone.utc).hour
        buckets[hr][rec.vehicle_class] += 1

    hourly: List[HourlyTrafficPoint] = []
    total = 0
    for hr in range(24):
        by_cls = dict(buckets[hr])
        hr_total = sum(by_cls.values())
        total += hr_total
        hourly.append(
            HourlyTrafficPoint(
                hour=hr,
                label=f"{hr:02d}:00",
                total=hr_total,
                by_class=by_cls,
            )
        )

    return HourlyStatsResponse(
        target_date=target_date,
        camera_key=camera_key,
        total_vehicles=total,
        hourly=hourly,
    )


def get_heatmap_data(
    db: Session,
    start_date: date,
    end_date: date,
    camera_key: Optional[str] = None,
) -> HeatmapResponse:
    """Compute weekday x hour traffic heatmap for a date range."""
    if end_date < start_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="end_date must be on or after start_date",
        )
    if (end_date - start_date).days > 90:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Date range cannot exceed 90 days",
        )

    start_dt = datetime.combine(start_date, time.min, tzinfo=timezone.utc)
    end_dt = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=timezone.utc)

    query = db.query(DetectionRecord).filter(
        DetectionRecord.detected_at >= start_dt,
        DetectionRecord.detected_at < end_dt,
    )
    if camera_key:
        query = query.filter(DetectionRecord.camera_key == camera_key)

    grid: Dict[tuple[int, int], int] = defaultdict(int)
    for rec in query.all():
        dt = rec.detected_at.astimezone(timezone.utc)
        grid[(dt.weekday(), dt.hour)] += 1

    cells: List[HeatmapCell] = []
    max_count = 0
    for day_idx, day_name in enumerate(DAY_NAMES):
        for hr in range(24):
            cnt = grid[(day_idx, hr)]
            if cnt > max_count:
                max_count = cnt
            cells.append(HeatmapCell(day=day_name, hour=hr, count=cnt))

    return HeatmapResponse(
        start_date=start_date,
        end_date=end_date,
        camera_key=camera_key,
        cells=cells,
        max_count=max_count,
    )


def get_camera_stats(db: Session, camera_key: str) -> CameraStatsResponse:
    """Return aggregate and current-hour stats for a specific camera."""
    cam = db.query(Camera).filter(Camera.camera_key == camera_key).first()
    if cam is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Camera '{camera_key}' not found",
        )

    rows = (
        db.query(DetectionRecord.vehicle_class, func.count(DetectionRecord.id))
        .filter(DetectionRecord.camera_key == camera_key)
        .group_by(DetectionRecord.vehicle_class)
        .all()
    )
    counts_by_class = {cls_name: int(cnt) for cls_name, cnt in rows}
    total_detections = sum(counts_by_class.values())

    hour_start = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    current_hour_count = (
        db.query(func.count(DetectionRecord.id))
        .filter(
            DetectionRecord.camera_key == camera_key,
            DetectionRecord.detected_at >= hour_start,
        )
        .scalar()
        or 0
    )

    return CameraStatsResponse(
        camera_key=camera_key,
        total_detections=total_detections,
        counts_by_class=counts_by_class,
        current_hour_count=int(current_hour_count),
        alert_threshold_per_hour=cam.alert_threshold_per_hour,
        threshold_exceeded=int(current_hour_count) >= cam.alert_threshold_per_hour,
    )


def get_admin_stats(db: Session) -> AdminStatsResponse:
    """Return system-wide administrative metrics."""
    cfg = get_settings()
    total_users = db.query(func.count(User.id)).scalar() or 0
    active_cameras = (
        db.query(func.count(Camera.id)).filter(Camera.is_active.is_(True)).scalar() or 0
    )
    total_detections = db.query(func.count(DetectionRecord.id)).scalar() or 0
    unacknowledged_alerts = (
        db.query(func.count(ThresholdAlert.id))
        .filter(ThresholdAlert.acknowledged.is_(False))
        .scalar()
        or 0
    )
    records_with_plate = (
        db.query(func.count(DetectionRecord.id))
        .filter(DetectionRecord.plate_text.is_not(None))
        .scalar()
        or 0
    )

    return AdminStatsResponse(
        total_users=int(total_users),
        active_cameras=int(active_cameras),
        total_detections=int(total_detections),
        unacknowledged_alerts=int(unacknowledged_alerts),
        lpr_enabled=cfg.enable_lpr,
        lpr_retention_hours=cfg.lpr_retention_hours,
        records_with_plate_text=int(records_with_plate),
    )
