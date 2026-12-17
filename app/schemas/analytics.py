"""Analytics, heatmap, and admin statistics schemas."""

from datetime import date
from typing import Dict, List, Optional

from pydantic import BaseModel


class HourlyTrafficPoint(BaseModel):
    hour: int
    label: str
    total: int
    by_class: Dict[str, int]


class HourlyStatsResponse(BaseModel):
    target_date: date
    camera_key: Optional[str]
    total_vehicles: int
    hourly: List[HourlyTrafficPoint]


class HeatmapCell(BaseModel):
    day: str
    hour: int
    count: int


class HeatmapResponse(BaseModel):
    start_date: date
    end_date: date
    camera_key: Optional[str]
    cells: List[HeatmapCell]
    max_count: int


class CameraStatsResponse(BaseModel):
    camera_key: str
    total_detections: int
    counts_by_class: Dict[str, int]
    current_hour_count: int
    alert_threshold_per_hour: int
    threshold_exceeded: bool


class AdminStatsResponse(BaseModel):
    total_users: int
    active_cameras: int
    total_detections: int
    unacknowledged_alerts: int
    lpr_enabled: bool
    lpr_retention_hours: int
    records_with_plate_text: int
