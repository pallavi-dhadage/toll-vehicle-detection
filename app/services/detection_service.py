"""Detection persistence and image/batch/ZIP processing service."""

import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.ml.pipeline import DetectionPipeline, get_pipeline
from app.models.camera import Camera
from app.models.detection import DetectionRecord
from app.schemas.detection import (
    BatchDetectionResponse,
    BatchFileResult,
    DetectedVehicle,
    DetectionRecordOut,
    ImageDetectionResponse,
    RecentDetectionsResponse,
)
from app.services.alert_service import evaluate_camera_threshold
from app.utils.file_validation import extract_images_from_zip, validate_image_bytes
from app.utils.image_utils import annotate_image_base64, decode_image_to_rgb


def _resolve_camera_line(
    db: Session, camera_key: Optional[str]
) -> Optional[Tuple[float, float, float, float]]:
    if not camera_key:
        return None
    cam = db.query(Camera).filter(Camera.camera_key == camera_key).first()
    if cam is None:
        return None
    return (cam.line_x1, cam.line_y1, cam.line_x2, cam.line_y2)


def persist_detections(
    db: Session,
    detections: List[dict],
    source_type: str,
    source_filename: Optional[str],
    camera_key: Optional[str],
    settings: Optional[Settings] = None,
) -> List[DetectionRecord]:
    """Save detection records to the database with LPR retention expiry if enabled."""
    cfg = settings or get_settings()
    now = datetime.now(timezone.utc)
    expires_at = (
        now + timedelta(hours=cfg.lpr_retention_hours) if cfg.enable_lpr else None
    )

    records: List[DetectionRecord] = []
    for det in detections:
        plate = det.get("plate_text") if cfg.enable_lpr else None
        rec = DetectionRecord(
            camera_key=camera_key,
            source_type=source_type,
            source_filename=source_filename,
            vehicle_class=det["vehicle_class"],
            confidence=float(det["confidence"]),
            track_id=det.get("track_id"),
            counted_crossing=bool(det.get("counted_crossing", False)),
            bbox_json=json.dumps(det.get("bbox", [])),
            plate_text=plate,
            plate_expires_at=expires_at if plate else None,
            detected_at=now,
        )
        db.add(rec)
        records.append(rec)

    db.commit()
    if camera_key:
        evaluate_camera_threshold(db, camera_key=camera_key, now=now)
    return records


def process_single_image(
    db: Session,
    filename: str,
    content: bytes,
    camera_key: Optional[str] = None,
    source_type: str = "image",
    include_annotated: bool = True,
    pipeline: Optional[DetectionPipeline] = None,
    settings: Optional[Settings] = None,
) -> ImageDetectionResponse:
    """Validate, detect, persist, and optionally annotate an uploaded image."""
    cfg = settings or get_settings()
    ml_pipeline = pipeline or get_pipeline()

    clean_name = validate_image_bytes(
        filename=filename,
        content=content,
        max_bytes=cfg.max_upload_size_bytes,
    )
    rgb = decode_image_to_rgb(content)
    raw_results = ml_pipeline.process_image(rgb)
    persist_detections(
        db=db,
        detections=raw_results,
        source_type=source_type,
        source_filename=clean_name,
        camera_key=camera_key,
        settings=cfg,
    )

    counts = dict(Counter(d["vehicle_class"] for d in raw_results))
    counting_line = _resolve_camera_line(db, camera_key)
    annotated_b64 = (
        annotate_image_base64(
            rgb_image=rgb,
            detections=raw_results,
            counting_line=counting_line,
            expose_plate=cfg.enable_lpr and cfg.expose_lpr_in_reports,
        )
        if include_annotated
        else None
    )

    # Redact plate text from API response unless explicitly enabled
    expose_plate = cfg.enable_lpr and cfg.expose_lpr_in_reports
    vehicles = [
        DetectedVehicle(
            vehicle_class=d["vehicle_class"],
            confidence=d["confidence"],
            bbox=d["bbox"],
            track_id=d.get("track_id"),
            counted_crossing=bool(d.get("counted_crossing", False)),
            plate_text=d.get("plate_text") if expose_plate else None,
        )
        for d in raw_results
    ]

    return ImageDetectionResponse(
        camera_key=camera_key,
        source_filename=clean_name,
        total_detected=len(vehicles),
        counts_by_class=counts,
        detections=vehicles,
        annotated_image_base64=annotated_b64,
        lpr_enabled=cfg.enable_lpr,
    )


def process_batch_images(
    db: Session,
    files: List[Tuple[str, bytes]],
    camera_key: Optional[str] = None,
    pipeline: Optional[DetectionPipeline] = None,
    settings: Optional[Settings] = None,
) -> BatchDetectionResponse:
    """Process multiple uploaded images with per-file error isolation."""
    cfg = settings or get_settings()
    results: List[BatchFileResult] = []
    processed = 0
    failed = 0
    total_vehicles = 0

    for filename, content in files:
        try:
            res = process_single_image(
                db=db,
                filename=filename,
                content=content,
                camera_key=camera_key,
                source_type="batch",
                include_annotated=False,
                pipeline=pipeline,
                settings=cfg,
            )
            processed += 1
            total_vehicles += res.total_detected
            results.append(
                BatchFileResult(
                    filename=res.source_filename,
                    status="ok",
                    total_detected=res.total_detected,
                    counts_by_class=res.counts_by_class,
                )
            )
        except Exception as exc:
            failed += 1
            results.append(
                BatchFileResult(
                    filename=filename,
                    status="error",
                    error=getattr(exc, "detail", str(exc)),
                )
            )

    return BatchDetectionResponse(
        processed_count=processed,
        failed_count=failed,
        total_vehicles=total_vehicles,
        results=results,
    )


def process_zip_archive(
    db: Session,
    zip_bytes: bytes,
    camera_key: Optional[str] = None,
    pipeline: Optional[DetectionPipeline] = None,
    settings: Optional[Settings] = None,
) -> BatchDetectionResponse:
    """Validate and process images inside an uploaded ZIP archive."""
    cfg = settings or get_settings()
    extracted, skipped = extract_images_from_zip(
        zip_bytes=zip_bytes,
        max_zip_bytes=cfg.max_zip_uncompressed_bytes,
        max_files=cfg.max_zip_files,
        max_uncompressed_bytes=cfg.max_zip_uncompressed_bytes,
        max_single_image_bytes=cfg.max_upload_size_bytes,
    )

    batch_res = process_batch_images(
        db=db,
        files=[(item.filename, item.content) for item in extracted],
        camera_key=camera_key,
        pipeline=pipeline,
        settings=cfg,
    )
    for skip_msg in skipped:
        batch_res.failed_count += 1
        batch_res.results.append(
            BatchFileResult(filename=skip_msg, status="skipped", error=skip_msg)
        )
    return batch_res


def get_recent_detections(
    db: Session,
    limit: int = 50,
    camera_key: Optional[str] = None,
    include_plate_for_admin: bool = False,
) -> RecentDetectionsResponse:
    """Return recent detection records with plate text redacted by default."""
    cfg = get_settings()
    query = db.query(DetectionRecord)
    if camera_key:
        query = query.filter(DetectionRecord.camera_key == camera_key)

    total = query.count()
    rows = query.order_by(DetectionRecord.detected_at.desc()).limit(limit).all()

    show_plate = include_plate_for_admin and cfg.enable_lpr and cfg.expose_lpr_in_reports
    items = [
        DetectionRecordOut(
            id=r.id,
            camera_key=r.camera_key,
            source_type=r.source_type,
            source_filename=r.source_filename,
            vehicle_class=r.vehicle_class,
            confidence=r.confidence,
            track_id=r.track_id,
            counted_crossing=r.counted_crossing,
            detected_at=r.detected_at,
            plate_text=r.plate_text if show_plate else None,
        )
        for r in rows
    ]
    return RecentDetectionsResponse(items=items, total=total)
