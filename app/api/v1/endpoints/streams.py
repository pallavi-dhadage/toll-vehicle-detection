"""Authorized camera stream management endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_operator_or_admin
from app.models.user import User
from app.schemas.camera import (
    CameraCreate,
    CameraListResponse,
    CameraResponse,
    CameraThresholdUpdate,
)
from app.services.stream_service import (
    create_camera,
    delete_camera,
    list_cameras,
    update_camera,
)

router = APIRouter(prefix="/streams", tags=["Camera Streams"])


@router.get("", response_model=CameraListResponse)
def get_streams(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """List all configured authorized camera feeds."""
    cameras = list_cameras(db)
    return CameraListResponse(cameras=cameras, total=len(cameras))


@router.post("", response_model=CameraResponse, status_code=status.HTTP_201_CREATED)
def add_stream(
    payload: CameraCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    """Register an authorized RTSP/HTTP/webcam camera feed."""
    return create_camera(db, payload)


@router.patch("/{camera_key}", response_model=CameraResponse)
def patch_stream(
    camera_key: str,
    payload: CameraThresholdUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    """Update alert threshold, counting line, or active status for a camera."""
    return update_camera(db, camera_key, payload)


@router.delete("/{camera_key}", status_code=status.HTTP_204_NO_CONTENT)
def remove_stream(
    camera_key: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    """Remove an authorized camera feed and stop its stream worker."""
    delete_camera(db, camera_key)
