"""Threshold alert schemas."""

from datetime import datetime
from typing import List

from pydantic import BaseModel, ConfigDict


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    camera_key: str
    hour_bucket: str
    vehicle_count: int
    threshold: int
    acknowledged: bool
    created_at: datetime


class AlertListResponse(BaseModel):
    alerts: List[AlertResponse]
    total: int
