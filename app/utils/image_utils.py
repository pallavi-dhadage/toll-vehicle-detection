"""Image decoding and bounding-box annotation helpers."""

import base64
import io
from typing import Iterable, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw


def decode_image_to_rgb(image_bytes: bytes) -> np.ndarray:
    """Decode raw image bytes into an RGB numpy array (H, W, 3)."""
    with Image.open(io.BytesIO(image_bytes)) as img:
        rgb = img.convert("RGB")
        return np.array(rgb)


def annotate_image_base64(
    rgb_image: np.ndarray,
    detections: Iterable[dict],
    counting_line: Optional[Tuple[float, float, float, float]] = None,
    expose_plate: bool = False,
) -> str:
    """Draw bounding boxes, labels, track IDs, and optional counting line; return base64 JPEG."""
    pil_img = Image.fromarray(rgb_image)
    draw = ImageDraw.Draw(pil_img)
    width, height = pil_img.size

    if counting_line is not None:
        x1, y1, x2, y2 = counting_line
        draw.line(
            [(x1 * width, y1 * height), (x2 * width, y2 * height)],
            fill=(255, 215, 0),
            width=3,
        )

    class_colors = {
        "car": (34, 197, 94),
        "truck": (239, 68, 68),
        "bus": (59, 130, 246),
        "motorcycle": (249, 115, 22),
        "bicycle": (168, 85, 247),
    }

    for det in detections:
        bbox = det.get("bbox", [])
        if len(bbox) != 4:
            continue
        x1, y1, x2, y2 = [float(v) for v in bbox]
        vclass = det.get("vehicle_class", "vehicle")
        conf = float(det.get("confidence", 0.0))
        track_id = det.get("track_id")
        color = class_colors.get(vclass, (255, 255, 255))

        draw.rectangle([x1, y1, x2, y2], outline=color, width=3)
        label = f"{vclass} {conf:.2f}"
        if track_id is not None:
            label = f"#{track_id} {label}"
        if expose_plate and det.get("plate_text"):
            label = f"{label} [{det['plate_text']}]"
        text_y = max(0.0, y1 - 14.0)
        draw.text((x1 + 2, text_y), label, fill=color)

    buf = io.BytesIO()
    pil_img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("ascii")
