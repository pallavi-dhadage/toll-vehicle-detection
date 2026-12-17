"""Detection endpoints: single image, batch, ZIP upload, and recent records."""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_operator_or_admin
from app.models.user import User, UserRole
from app.schemas.detection import (
    BatchDetectionResponse,
    ImageDetectionResponse,
    RecentDetectionsResponse,
)
from app.services.detection_service import (
    get_recent_detections,
    process_batch_images,
    process_single_image,
    process_zip_archive,
)

router = APIRouter(prefix="/detections", tags=["Detections"])


@router.post("/image", response_model=ImageDetectionResponse)
async def detect_image(
    file: UploadFile = File(...),
    camera_key: Optional[str] = Query(default=None),
    source_type: str = Query(default="image", pattern=r"^(image|webcam)$"),
    include_annotated: bool = Query(default=True),
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    """Detect vehicles in a single uploaded image or webcam snapshot."""
    content = await file.read()
    return process_single_image(
        db=db,
        filename=file.filename or "upload.jpg",
        content=content,
        camera_key=camera_key,
        source_type=source_type,
        include_annotated=include_annotated,
    )


@router.post("/batch", response_model=BatchDetectionResponse)
async def detect_batch(
    files: List[UploadFile] = File(...),
    camera_key: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    """Detect vehicles across multiple uploaded images."""
    loaded = []
    for f in files:
        loaded.append((f.filename or "upload.jpg", await f.read()))
    return process_batch_images(db=db, files=loaded, camera_key=camera_key)


@router.post("/zip", response_model=BatchDetectionResponse)
async def detect_zip(
    file: UploadFile = File(...),
    camera_key: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_operator_or_admin),
):
    """Validate and process images inside an uploaded ZIP archive."""
    zip_bytes = await file.read()
    return process_zip_archive(db=db, zip_bytes=zip_bytes, camera_key=camera_key)


@router.get("/recent", response_model=RecentDetectionsResponse)
def list_recent_detections(
    limit: int = Query(default=50, ge=1, le=500),
    camera_key: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return recent vehicle detections (plate text redacted by default)."""
    return get_recent_detections(
        db=db,
        limit=limit,
        camera_key=camera_key,
        include_plate_for_admin=(current_user.role == UserRole.ADMIN),
    )
