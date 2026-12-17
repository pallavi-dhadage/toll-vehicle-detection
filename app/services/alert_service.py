"""Threshold alert evaluation and management service."""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.alert import ThresholdAlert
from app.models.camera import Camera
from app.models.detection import DetectionRecord


def evaluate_camera_threshold(
    db: Session,
    camera_key: Optional[str],
    now: Optional[datetime] = None,
) -> Optional[ThresholdAlert]:
    """Check if a camera's current-hour vehicle count exceeds its threshold."""
    if not camera_key:
        return None

    camera = db.query(Camera).filter(Camera.camera_key == camera_key).first()
    if camera is None:
        return None

    ref = now or datetime.now(timezone.utc)
    hour_start = ref.replace(minute=0, second=0, microsecond=0)
    hour_bucket = hour_start.strftime("%Y-%m-%d %H:00")

    current_count = (
        db.query(func.count(DetectionRecord.id))
        .filter(
            DetectionRecord.camera_key == camera_key,
            DetectionRecord.detected_at >= hour_start,
        )
        .scalar()
        or 0
    )

    if current_count < camera.alert_threshold_per_hour:
        return None

    existing_alert = (
        db.query(ThresholdAlert)
        .filter(
            ThresholdAlert.camera_key == camera_key,
            ThresholdAlert.hour_bucket == hour_bucket,
        )
        .first()
    )
    if existing_alert is not None:
        if current_count > existing_alert.vehicle_count:
            existing_alert.vehicle_count = int(current_count)
            db.commit()
            db.refresh(existing_alert)
        return existing_alert

    alert = ThresholdAlert(
        camera_key=camera_key,
        hour_bucket=hour_bucket,
        vehicle_count=int(current_count),
        threshold=camera.alert_threshold_per_hour,
        acknowledged=False,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


def list_alerts(db: Session, unacknowledged_only: bool = False) -> List[ThresholdAlert]:
    query = db.query(ThresholdAlert)
    if unacknowledged_only:
        query = query.filter(ThresholdAlert.acknowledged.is_(False))
    return query.order_by(ThresholdAlert.created_at.desc()).limit(100).all()


def acknowledge_alert(db: Session, alert_id: int) -> ThresholdAlert:
    alert = db.query(ThresholdAlert).filter(ThresholdAlert.id == alert_id).first()
    if alert is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert {alert_id} not found",
        )
    alert.acknowledged = True
    db.commit()
    db.refresh(alert)
    return alert
