"""Authorized camera stream schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CountingLine(BaseModel):
    x1: float = Field(default=0.0, ge=0.0, le=1.0)
    y1: float = Field(default=0.55, ge=0.0, le=1.0)
    x2: float = Field(default=1.0, ge=0.0, le=1.0)
    y2: float = Field(default=0.55, ge=0.0, le=1.0)


class CameraCreate(BaseModel):
    camera_key: str = Field(min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    name: str = Field(min_length=2, max_length=128)
    stream_url: str = Field(min_length=5, max_length=512)
    location: str = Field(default="Plaza Lane", max_length=128)
    angle: str = Field(default="front", pattern=r"^(front|side|overhead|rear)$")
    counting_line: CountingLine = Field(default_factory=CountingLine)
    alert_threshold_per_hour: int = Field(default=100, ge=1, le=100000)
    authorization_confirmed: bool = Field(
        default=False,
        description="Must explicitly confirm camera feed is authorized for monitoring.",
    )

    @field_validator("stream_url")
    @classmethod
    def validate_stream_scheme(cls, value: str) -> str:
        allowed_prefixes = ("rtsp://", "rtsps://", "http://", "https://", "webcam://")
        if not value.lower().startswith(allowed_prefixes):
            raise ValueError(
                "stream_url must start with rtsp://, rtsps://, http://, https://, or webcam://"
            )
        return value

    @field_validator("authorization_confirmed")
    @classmethod
    def must_confirm_authorization(cls, value: bool) -> bool:
        if not value:
            raise ValueError(
                "Camera authorization must be confirmed (authorization_confirmed=true)"
            )
        return value


class CameraThresholdUpdate(BaseModel):
    alert_threshold_per_hour: Optional[int] = Field(default=None, ge=1, le=100000)
    counting_line: Optional[CountingLine] = None
    is_active: Optional[bool] = None


class CameraResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    camera_key: str
    name: str
    stream_url: str
    location: str
    angle: str
    line_x1: float
    line_y1: float
    line_x2: float
    line_y2: float
    alert_threshold_per_hour: int
    is_active: bool
    authorization_confirmed: bool
    created_at: datetime


class CameraListResponse(BaseModel):
    cameras: List[CameraResponse]
    total: int
