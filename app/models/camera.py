"""Authorized camera feed model."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Camera(Base):
    __tablename__ = "cameras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    camera_key: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    stream_url: Mapped[str] = mapped_column(String(512), nullable=False)
    location: Mapped[str] = mapped_column(String(128), nullable=False, default="Plaza Lane")
    angle: Mapped[str] = mapped_column(String(32), nullable=False, default="front")
    # Normalized [0.0..1.0] horizontal/diagonal counting line coordinates
    line_x1: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    line_y1: Mapped[float] = mapped_column(Float, nullable=False, default=0.55)
    line_x2: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    line_y2: Mapped[float] = mapped_column(Float, nullable=False, default=0.55)
    alert_threshold_per_hour: Mapped[int] = mapped_column(
        Integer, nullable=False, default=100
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    authorization_confirmed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
