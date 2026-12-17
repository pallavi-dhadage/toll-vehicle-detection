"""Multi-object tracker (DeepSORT-style IoU + Hungarian assignment) and line-crossing counter."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

import numpy as np

from app.ml.detector import RawDetection


def _compute_iou(box_a: List[float], box_b: List[float]) -> float:
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)
    inter_w = max(0.0, inter_x2 - inter_x1)
    inter_h = max(0.0, inter_y2 - inter_y1)
    inter_area = inter_w * inter_h
    if inter_area <= 0.0:
        return 0.0
    area_a = max(0.0, (ax2 - ax1) * (ay2 - ay1))
    area_b = max(0.0, (bx2 - bx1) * (by2 - by1))
    union = area_a + area_b - inter_area
    return inter_area / union if union > 0.0 else 0.0


def _segments_intersect(
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    q1: Tuple[float, float],
    q2: Tuple[float, float],
) -> bool:
    """Return True if line segment p1-p2 intersects segment q1-q2."""

    def orientation(a, b, c) -> int:
        val = (b[1] - a[1]) * (c[0] - b[0]) - (b[0] - a[0]) * (c[1] - b[1])
        if abs(val) < 1e-6:
            return 0
        return 1 if val > 0 else 2

    def on_segment(a, b, c) -> bool:
        return (
            min(a[0], c[0]) <= b[0] <= max(a[0], c[0])
            and min(a[1], c[1]) <= b[1] <= max(a[1], c[1])
        )

    o1 = orientation(p1, p2, q1)
    o2 = orientation(p1, p2, q2)
    o3 = orientation(q1, q2, p1)
    o4 = orientation(q1, q2, p2)

    if o1 != o2 and o3 != o4:
        return True
    if o1 == 0 and on_segment(p1, q1, p2):
        return True
    if o2 == 0 and on_segment(p1, q2, p2):
        return True
    if o3 == 0 and on_segment(q1, p1, q2):
        return True
    if o4 == 0 and on_segment(q1, p2, q2):
        return True
    return False


def _centroid(bbox: List[float]) -> Tuple[float, float]:
    return ((bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0)


@dataclass
class TrackState:
    track_id: int
    vehicle_class: str
    bbox: List[float]
    confidence: float
    prev_centroid: Tuple[float, float]
    curr_centroid: Tuple[float, float]
    missed_frames: int = 0
    counted: bool = False


@dataclass
class TrackedDetection:
    track_id: int
    vehicle_class: str
    confidence: float
    bbox: List[float]
    counted_crossing: bool = False


class VehicleTracker:
    """Tracks vehicles across consecutive video frames and counts unique line crossings."""

    def __init__(self, max_age: int = 30, iou_threshold: float = 0.30) -> None:
        self.max_age = max_age
        self.iou_threshold = iou_threshold
        self._next_id = 1
        self._tracks: Dict[int, TrackState] = {}
        self.counted_ids: Set[int] = set()

    def update(
        self,
        detections: List[RawDetection],
        frame_width: int,
        frame_height: int,
        counting_line: Tuple[float, float, float, float] = (0.0, 0.55, 1.0, 0.55),
    ) -> List[TrackedDetection]:
        """Match detections to active tracks and detect counting-line crossings."""
        line_start = (counting_line[0] * frame_width, counting_line[1] * frame_height)
        line_end = (counting_line[2] * frame_width, counting_line[3] * frame_height)

        track_ids = list(self._tracks.keys())
        matched_tracks: Set[int] = set()
        matched_dets: Set[int] = set()

        if track_ids and detections:
            iou_matrix = np.zeros((len(track_ids), len(detections)), dtype=np.float32)
            for ti, tid in enumerate(track_ids):
                for di, det in enumerate(detections):
                    iou_matrix[ti, di] = _compute_iou(self._tracks[tid].bbox, det.bbox)

            pairs = self._assign_pairs(iou_matrix)
            for ti, di in pairs:
                if iou_matrix[ti, di] >= self.iou_threshold:
                    tid = track_ids[ti]
                    det = detections[di]
                    track = self._tracks[tid]
                    track.prev_centroid = track.curr_centroid
                    track.curr_centroid = _centroid(det.bbox)
                    track.bbox = det.bbox
                    track.confidence = det.confidence
                    track.vehicle_class = det.vehicle_class
                    track.missed_frames = 0
                    matched_tracks.add(tid)
                    matched_dets.add(di)

        # Age unmatched tracks
        for tid in track_ids:
            if tid not in matched_tracks:
                self._tracks[tid].missed_frames += 1
                if self._tracks[tid].missed_frames > self.max_age:
                    del self._tracks[tid]

        # Create new tracks for unmatched detections
        for di, det in enumerate(detections):
            if di not in matched_dets:
                tid = self._next_id
                self._next_id += 1
                center = _centroid(det.bbox)
                self._tracks[tid] = TrackState(
                    track_id=tid,
                    vehicle_class=det.vehicle_class,
                    bbox=det.bbox,
                    confidence=det.confidence,
                    prev_centroid=center,
                    curr_centroid=center,
                )
                matched_tracks.add(tid)

        results: List[TrackedDetection] = []
        for tid in matched_tracks:
            track = self._tracks[tid]
            just_crossed = False
            if not track.counted and _segments_intersect(
                track.prev_centroid, track.curr_centroid, line_start, line_end
            ):
                track.counted = True
                self.counted_ids.add(tid)
                just_crossed = True

            results.append(
                TrackedDetection(
                    track_id=track.track_id,
                    vehicle_class=track.vehicle_class,
                    confidence=track.confidence,
                    bbox=track.bbox,
                    counted_crossing=just_crossed,
                )
            )
        return results

    @staticmethod
    def _assign_pairs(iou_matrix: np.ndarray) -> List[Tuple[int, int]]:
        """Solve optimal bipartite assignment using SciPy Hungarian algorithm if available."""
        try:
            from scipy.optimize import linear_sum_assignment

            row_ind, col_ind = linear_sum_assignment(-iou_matrix)
            return list(zip(row_ind.tolist(), col_ind.tolist()))
        except ImportError:
            # Greedy fallback
            pairs: List[Tuple[int, int]] = []
            used_rows: Set[int] = set()
            used_cols: Set[int] = set()
            flat_indices = np.argsort(-iou_matrix, axis=None)
            cols = iou_matrix.shape[1]
            for idx in flat_indices:
                r, c = divmod(int(idx), cols)
                if r not in used_rows and c not in used_cols:
                    pairs.append((r, c))
                    used_rows.add(r)
                    used_cols.add(c)
            return pairs
