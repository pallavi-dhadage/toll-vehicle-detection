"""Detection request and response schemas."""

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class DetectedVehicle(BaseModel):
    vehicle_class: str
    confidence: float = Field(ge=0.0, le=1.0)
    bbox: List[float] = Field(min_length=4, max_length=4)
    track_id: Optional[int] = None
    counted_crossing: bool = False
    plate_text: Optional[str] = None


class ImageDetectionResponse(BaseModel):
    camera_key: Optional[str] = None
    source_filename: str
    total_detected: int
    counts_by_class: Dict[str, int]
    detections: List[DetectedVehicle]
    annotated_image_base64: Optional[str] = None
    lpr_enabled: bool = False


class BatchFileResult(BaseModel):
    filename: str
    status: str
    total_detected: int = 0
    counts_by_class: Dict[str, int] = Field(default_factory=dict)
    error: Optional[str] = None


class BatchDetectionResponse(BaseModel):
    processed_count: int
    failed_count: int
    total_vehicles: int
    results: List[BatchFileResult]


class DetectionRecordOut(BaseModel):
    id: int
    camera_key: Optional[str]
    source_type: str
    source_filename: Optional[str]
    vehicle_class: str
    confidence: float
    track_id: Optional[int]
    counted_crossing: bool
    detected_at: datetime
    plate_text: Optional[str] = None


class RecentDetectionsResponse(BaseModel):
    items: List[DetectionRecordOut]
    total: int
