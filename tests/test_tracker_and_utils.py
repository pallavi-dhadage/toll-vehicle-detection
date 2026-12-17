"""Unit tests for vehicle tracking, line-crossing deduplication, and optional OCR."""

import numpy as np

from app.ml.detector import RawDetection
from app.ml.ocr import OptionalPlateOCR
from app.ml.tracker import VehicleTracker


def test_tracker_counts_crossing_only_once():
    tracker = VehicleTracker(max_age=5, iou_threshold=0.2)
    line = (0.0, 0.5, 1.0, 0.5)  # Horizontal line at y = 50px in 100x100 frame

    # Frame 1: car above the line (y center = 32.5)
    res1 = tracker.update(
        [RawDetection("car", 0.9, [20, 20, 60, 45])],
        frame_width=100,
        frame_height=100,
        counting_line=line,
    )
    assert len(res1) == 1
    assert res1[0].counted_crossing is False
    tid = res1[0].track_id

    # Frame 2: same car moves across the line (y center = 50.0, IoU > 0.2)
    res2 = tracker.update(
        [RawDetection("car", 0.92, [20, 35, 60, 65])],
        frame_width=100,
        frame_height=100,
        counting_line=line,
    )
    assert res2[0].track_id == tid
    assert res2[0].counted_crossing is True

    # Frame 3: car continues past the line; must NOT increment crossing count again
    res3 = tracker.update(
        [RawDetection("car", 0.91, [20, 48, 60, 78])],
        frame_width=100,
        frame_height=100,
        counting_line=line,
    )
    assert res3[0].track_id == tid
    assert res3[0].counted_crossing is False
    assert len(tracker.counted_ids) == 1


def test_optional_ocr_disabled_by_default():
    ocr = OptionalPlateOCR(enabled=False)
    dummy = np.zeros((64, 64, 3), dtype=np.uint8)
    assert ocr.extract_plate(dummy, [0, 0, 64, 64]) is None
