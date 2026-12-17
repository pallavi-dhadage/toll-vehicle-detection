"""Privacy retention and deletion controls for optional license-plate data."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.detection import DetectionRecord


def purge_expired_plates(db: Session, now: datetime | None = None) -> int:
    """Clear plate_text on records whose retention window has expired."""
    ref = now or datetime.now(timezone.utc)
    expired = (
        db.query(DetectionRecord)
        .filter(
            DetectionRecord.plate_text.is_not(None),
            DetectionRecord.plate_expires_at.is_not(None),
            DetectionRecord.plate_expires_at <= ref,
        )
        .all()
    )
    for rec in expired:
        rec.plate_text = None
        rec.plate_expires_at = None
    db.commit()
    return len(expired)


def purge_all_plates(db: Session) -> int:
    """Immediately delete all stored plate_text values (right-to-erasure / policy reset)."""
    records = (
        db.query(DetectionRecord)
        .filter(DetectionRecord.plate_text.is_not(None))
        .all()
    )
    for rec in records:
        rec.plate_text = None
        rec.plate_expires_at = None
    db.commit()
    return len(records)
