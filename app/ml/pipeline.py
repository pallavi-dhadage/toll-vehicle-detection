"""Unified ML pipeline coordinating detection, per-camera tracking, and optional LPR."""

from threading import Lock
from typing import Dict, List, Optional, Tuple

import numpy as np

from app.core.config import Settings, get_settings
from app.ml.detector import VehicleDetector
from app.ml.ocr import OptionalPlateOCR
from app.ml.tracker import TrackedDetection, VehicleTracker


class DetectionPipeline:
    """Thread-safe coordinator for image and stream vehicle analytics."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()
        self.detector = VehicleDetector(
            weights_path=self.settings.yolo_weights_path,
            device=self.settings.ml_device,
            confidence_threshold=self.settings.detection_confidence_threshold,
            mock_mode=self.settings.mock_ml_inference,
        )
        self.ocr = OptionalPlateOCR(
            enabled=self.settings.enable_lpr,
            expose_in_logs=self.settings.expose_lpr_in_logs,
        )
        self._trackers: Dict[str, VehicleTracker] = {}
        self._lock = Lock()

    def _get_tracker(self, camera_key: str) -> VehicleTracker:
        with self._lock:
            if camera_key not in self._trackers:
                self._trackers[camera_key] = VehicleTracker(
                    max_age=self.settings.tracker_max_age,
                    iou_threshold=self.settings.tracker_iou_threshold,
                )
            return self._trackers[camera_key]

    def reset_tracker(self, camera_key: str) -> None:
        with self._lock:
            self._trackers.pop(camera_key, None)

    def process_image(self, rgb_image: np.ndarray) -> List[dict]:
        """Run single-image detection without cross-frame tracking."""
        raw = self.detector.detect(rgb_image)
        results: List[dict] = []
        for det in raw:
            plate = self.ocr.extract_plate(rgb_image, det.bbox)
            results.append(
                {
                    "vehicle_class": det.vehicle_class,
                    "confidence": det.confidence,
                    "bbox": det.bbox,
                    "track_id": None,
                    "counted_crossing": False,
                    "plate_text": plate,
                }
            )
        return results

    def process_stream_frame(
        self,
        camera_key: str,
        rgb_image: np.ndarray,
        counting_line: Tuple[float, float, float, float] = (0.0, 0.55, 1.0, 0.55),
    ) -> List[dict]:
        """Run detection + DeepSORT-style tracking + line-crossing check for a camera frame."""
        h, w = rgb_image.shape[:2]
        raw = self.detector.detect(rgb_image)
        tracker = self._get_tracker(camera_key)
        tracked: List[TrackedDetection] = tracker.update(
            raw, frame_width=w, frame_height=h, counting_line=counting_line
        )
        results: List[dict] = []
        for det in tracked:
            plate = self.ocr.extract_plate(rgb_image, det.bbox)
            results.append(
                {
                    "vehicle_class": det.vehicle_class,
                    "confidence": det.confidence,
                    "bbox": det.bbox,
                    "track_id": det.track_id,
                    "counted_crossing": det.counted_crossing,
                    "plate_text": plate,
                }
            )
        return results


_pipeline_instance: Optional[DetectionPipeline] = None


def get_pipeline() -> DetectionPipeline:
    """Return singleton DetectionPipeline instance."""
    global _pipeline_instance
    if _pipeline_instance is None:
        _pipeline_instance = DetectionPipeline()
    return _pipeline_instance
