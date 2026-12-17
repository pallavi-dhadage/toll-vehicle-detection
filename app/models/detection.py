"""Vehicle detection record model with privacy-aware LPR fields."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DetectionRecord(Base):
    __tablename__ = "detection_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    camera_key: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("cameras.camera_key", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="image"
    )
    source_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    vehicle_class: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    track_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    counted_crossing: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    bbox_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")

    # Optional License Plate Recognition (disabled by default; retention-controlled)
    plate_text: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    plate_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )

    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
