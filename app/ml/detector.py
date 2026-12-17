"""YOLOv8 vehicle detector with CPU-only support and deterministic mock mode."""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import numpy as np

logger = logging.getLogger(__name__)

# Standard COCO class IDs for YOLOv8
VEHICLE_CLASS_MAP = {
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}


@dataclass
class RawDetection:
    vehicle_class: str
    confidence: float
    bbox: List[float]  # [x1, y1, x2, y2] in pixel coordinates


class VehicleDetector:
    """Wrapper around Ultralytics YOLOv8 for vehicle detection."""

    def __init__(
        self,
        weights_path: Path,
        device: str = "cpu",
        confidence_threshold: float = 0.45,
        mock_mode: bool = False,
    ) -> None:
        self.weights_path = Path(weights_path)
        self.device = device
        self.confidence_threshold = confidence_threshold
        self.mock_mode = mock_mode
        self._model = None

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def load(self) -> None:
        """Load YOLOv8 weights if not in mock mode."""
        if self.mock_mode or self._model is not None:
            return
        if not self.weights_path.exists():
            raise FileNotFoundError(
                f"YOLO weights file not found at '{self.weights_path}'. "
                "Download weights (e.g., yolov8n.pt) or set MOCK_ML_INFERENCE=true."
            )
        from ultralytics import YOLO

        self._model = YOLO(str(self.weights_path))
        logger.info("Loaded YOLOv8 weights from %s on device=%s", self.weights_path, self.device)

    def detect(self, rgb_image: np.ndarray) -> List[RawDetection]:
        """Run vehicle detection on an RGB numpy array (H, W, 3)."""
        if self.mock_mode:
            return self._mock_detect(rgb_image)

        if self._model is None:
            self.load()

        results = self._model.predict(
            source=rgb_image,
            conf=self.confidence_threshold,
            device=self.device,
            verbose=False,
        )
        detections: List[RawDetection] = []
        for result in results:
            if result.boxes is None:
                continue
            for box in result.boxes:
                cls_id = int(box.cls[0])
                if cls_id not in VEHICLE_CLASS_MAP:
                    continue
                conf = float(box.conf[0])
                if conf < self.confidence_threshold:
                    continue
                coords = [round(float(v), 2) for v in box.xyxy[0].tolist()]
                detections.append(
                    RawDetection(
                        vehicle_class=VEHICLE_CLASS_MAP[cls_id],
                        confidence=round(conf, 4),
                        bbox=coords,
                    )
                )
        return detections

    @staticmethod
    def _mock_detect(rgb_image: np.ndarray) -> List[RawDetection]:
        """Deterministic synthetic detection for offline/CPU-free testing."""
        h, w = rgb_image.shape[:2]
        return [
            RawDetection(
                vehicle_class="car",
                confidence=0.91,
                bbox=[round(w * 0.2, 2), round(h * 0.4, 2), round(w * 0.45, 2), round(h * 0.7, 2)],
            ),
            RawDetection(
                vehicle_class="truck",
                confidence=0.84,
                bbox=[round(w * 0.55, 2), round(h * 0.3, 2), round(w * 0.85, 2), round(h * 0.75, 2)],
            ),
        ]
