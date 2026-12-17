"""Authorized camera stream management and WebSocket broadcast hub."""

import asyncio
import logging
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Set

from fastapi import HTTPException, WebSocket, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.ml.pipeline import get_pipeline
from app.models.camera import Camera
from app.schemas.camera import CameraCreate, CameraThresholdUpdate
from app.services.detection_service import persist_detections
from app.utils.image_utils import annotate_image_base64

logger = logging.getLogger(__name__)


class StreamHub:
    """Manages authorized WebSocket subscribers and optional RTSP/HTTP worker tasks."""

    def __init__(self) -> None:
        self._connections: Dict[str, Set[WebSocket]] = defaultdict(set)
        self._workers: Dict[str, asyncio.Task] = {}

    async def connect(self, camera_key: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[camera_key].add(websocket)

    def disconnect(self, camera_key: str, websocket: WebSocket) -> None:
        self._connections[camera_key].discard(websocket)

    def subscriber_count(self, camera_key: str) -> int:
        return len(self._connections.get(camera_key, set()))

    async def broadcast(self, camera_key: str, payload: dict) -> None:
        dead: List[WebSocket] = []
        for ws in list(self._connections.get(camera_key, set())):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._connections[camera_key].discard(ws)

    def start_worker_if_needed(self, camera: Camera) -> None:
        """Start an async capture loop for RTSP/HTTP streams when not already running."""
        if camera.stream_url.startswith("webcam://"):
            return
        existing = self._workers.get(camera.camera_key)
        if existing and not existing.done():
            return
        try:
            loop = asyncio.get_running_loop()
            self._workers[camera.camera_key] = loop.create_task(
                self._capture_loop(camera.camera_key)
            )
        except RuntimeError:
            # No running event loop (e.g., synchronous unit tests)
            pass

    def stop_worker(self, camera_key: str) -> None:
        task = self._workers.pop(camera_key, None)
        if task and not task.done():
            task.cancel()

    async def _capture_loop(self, camera_key: str) -> None:
        """Read frames from an authorized RTSP/HTTP feed and broadcast annotated previews."""
        try:
            import cv2
        except ImportError:
            logger.warning("OpenCV not installed; RTSP/HTTP capture disabled for %s", camera_key)
            return

        pipeline = get_pipeline()
        cfg = get_settings()
        cap = None
        try:
            while True:
                if self.subscriber_count(camera_key) == 0:
                    await asyncio.sleep(1.0)
                    continue

                db = SessionLocal()
                try:
                    cam = db.query(Camera).filter(Camera.camera_key == camera_key).first()
                    if cam is None or not cam.is_active:
                        break
                    stream_url = cam.stream_url
                    line = (cam.line_x1, cam.line_y1, cam.line_x2, cam.line_y2)
                finally:
                    db.close()

                if cap is None or not cap.isOpened():
                    cap = cv2.VideoCapture(stream_url)
                    if not cap.isOpened():
                        await self.broadcast(
                            camera_key,
                            {"type": "status", "camera_key": camera_key, "status": "reconnecting"},
                        )
                        await asyncio.sleep(3.0)
                        continue

                ok, frame_bgr = cap.read()
                if not ok or frame_bgr is None:
                    cap.release()
                    cap = None
                    await asyncio.sleep(1.0)
                    continue

                rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
                detections = pipeline.process_stream_frame(
                    camera_key=camera_key, rgb_image=rgb, counting_line=line
                )

                # Persist only newly crossed vehicles (or first-time detections) to avoid duplicates
                crossed = [d for d in detections if d.get("counted_crossing")]
                if crossed:
                    db = SessionLocal()
                    try:
                        persist_detections(
                            db=db,
                            detections=crossed,
                            source_type="stream",
                            source_filename=camera_key,
                            camera_key=camera_key,
                            settings=cfg,
                        )
                    finally:
                        db.close()

                annotated_b64 = annotate_image_base64(
                    rgb_image=rgb,
                    detections=detections,
                    counting_line=line,
                    expose_plate=cfg.enable_lpr and cfg.expose_lpr_in_reports,
                )
                counts = dict(Counter(d["vehicle_class"] for d in detections))
                await self.broadcast(
                    camera_key,
                    {
                        "type": "frame",
                        "camera_key": camera_key,
                        "counts_by_class": counts,
                        "total_in_frame": len(detections),
                        "new_crossings": len(crossed),
                        "annotated_image_base64": annotated_b64,
                    },
                )
                await asyncio.sleep(0.25)
        except asyncio.CancelledError:
            pass
        finally:
            if cap is not None:
                cap.release()


stream_hub = StreamHub()


def list_cameras(db: Session) -> List[Camera]:
    return db.query(Camera).order_by(Camera.created_at.desc()).all()


def create_camera(db: Session, payload: CameraCreate) -> Camera:
    existing = (
        db.query(Camera).filter(Camera.camera_key == payload.camera_key).first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Camera '{payload.camera_key}' already exists",
        )

    cam = Camera(
        camera_key=payload.camera_key,
        name=payload.name,
        stream_url=payload.stream_url,
        location=payload.location,
        angle=payload.angle,
        line_x1=payload.counting_line.x1,
        line_y1=payload.counting_line.y1,
        line_x2=payload.counting_line.x2,
        line_y2=payload.counting_line.y2,
        alert_threshold_per_hour=payload.alert_threshold_per_hour,
        is_active=True,
        authorization_confirmed=payload.authorization_confirmed,
    )
    db.add(cam)
    db.commit()
    db.refresh(cam)
    stream_hub.start_worker_if_needed(cam)
    return cam


def update_camera(
    db: Session, camera_key: str, payload: CameraThresholdUpdate
) -> Camera:
    cam = db.query(Camera).filter(Camera.camera_key == camera_key).first()
    if cam is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Camera '{camera_key}' not found",
        )
    if payload.alert_threshold_per_hour is not None:
        cam.alert_threshold_per_hour = payload.alert_threshold_per_hour
    if payload.counting_line is not None:
        cam.line_x1 = payload.counting_line.x1
        cam.line_y1 = payload.counting_line.y1
        cam.line_x2 = payload.counting_line.x2
        cam.line_y2 = payload.counting_line.y2
    if payload.is_active is not None:
        cam.is_active = payload.is_active
    db.commit()
    db.refresh(cam)
    return cam


def delete_camera(db: Session, camera_key: str) -> None:
    cam = db.query(Camera).filter(Camera.camera_key == camera_key).first()
    if cam is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Camera '{camera_key}' not found",
        )
    stream_hub.stop_worker(camera_key)
    db.delete(cam)
    db.commit()
