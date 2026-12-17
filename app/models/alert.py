"""Threshold alert model for per-camera traffic spikes."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ThresholdAlert(Base):
    __tablename__ = "threshold_alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    camera_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    hour_bucket: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    vehicle_count: Mapped[int] = mapped_column(Integer, nullable=False)
    threshold: Mapped[int] = mapped_column(Integer, nullable=False)
    acknowledged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
