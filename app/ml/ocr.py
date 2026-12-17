"""Optional PaddleOCR license-plate recognition (disabled by default)."""

import logging
import re
from typing import List, Optional

import numpy as np

logger = logging.getLogger(__name__)
_PLATE_PATTERN = re.compile(r"[A-Z0-9]{4,12}")


class OptionalPlateOCR:
    """Lazy-loaded OCR wrapper. Remains inactive unless ENABLE_LPR=true."""

    def __init__(self, enabled: bool = False, expose_in_logs: bool = False) -> None:
        self.enabled = enabled
        self.expose_in_logs = expose_in_logs
        self._ocr = None

    def _load(self) -> None:
        if self._ocr is not None or not self.enabled:
            return
        try:
            from paddleocr import PaddleOCR

            self._ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
            logger.info("PaddleOCR initialized for optional LPR.")
        except ImportError:
            logger.warning(
                "ENABLE_LPR=true but paddleocr is not installed. "
                "Install requirements-ocr.txt to enable plate recognition."
            )
            self.enabled = False

    def extract_plate(
        self, rgb_image: np.ndarray, bbox: List[float]
    ) -> Optional[str]:
        """Extract sanitized alphanumeric plate text from a vehicle crop, or None."""
        if not self.enabled:
            return None

        self._load()
        if self._ocr is None:
            return None

        h, w = rgb_image.shape[:2]
        x1 = max(0, int(bbox[0]))
        y1 = max(0, int(bbox[1]))
        x2 = min(w, int(bbox[2]))
        y2 = min(h, int(bbox[3]))
        if x2 <= x1 or y2 <= y1:
            return None

        crop = rgb_image[y1:y2, x1:x2]
        result = self._ocr.ocr(crop, cls=True)
        if not result or not result[0]:
            return None

        candidates = []
        for line in result[0]:
            text = str(line[1][0]).upper().replace(" ", "").replace("-", "")
            match = _PLATE_PATTERN.search(text)
            if match:
                candidates.append(match.group(0))

        plate = candidates[0] if candidates else None
        if plate and self.expose_in_logs:
            logger.info("Detected plate candidate: %s", plate)
        return plate
