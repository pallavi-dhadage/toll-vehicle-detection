"""Daily Excel (.xlsx) traffic report generation service."""

import io
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from typing import Optional

from openpyxl import Workbook
from openpyxl.styles import Font
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.detection import DetectionRecord
from app.services.analytics_service import get_hourly_stats


def generate_daily_excel_report(
    db: Session,
    target_date: date,
    camera_key: Optional[str] = None,
) -> bytes:
    """Build a multi-sheet Excel workbook for a given UTC date."""
    cfg = get_settings()
    expose_plate = cfg.enable_lpr and cfg.expose_lpr_in_reports

    start_dt = datetime.combine(target_date, time.min, tzinfo=timezone.utc)
    end_dt = start_dt + timedelta(days=1)

    query = db.query(DetectionRecord).filter(
        DetectionRecord.detected_at >= start_dt,
        DetectionRecord.detected_at < end_dt,
    )
    if camera_key:
        query = query.filter(DetectionRecord.camera_key == camera_key)

    records = query.order_by(DetectionRecord.detected_at.asc()).all()
    hourly = get_hourly_stats(db, target_date=target_date, camera_key=camera_key)
    class_counts = Counter(r.vehicle_class for r in records)

    wb = Workbook()

    # Sheet 1: Summary
    ws_summary = wb.active
    ws_summary.title = "Summary"
    ws_summary.append(["TollPlaza AI Daily Traffic Report"])
    ws_summary["A1"].font = Font(bold=True, size=14)
    ws_summary.append(["Date (UTC)", target_date.isoformat()])
    ws_summary.append(["Camera Filter", camera_key or "All Cameras"])
    ws_summary.append(["Total Detections", len(records)])
    ws_summary.append(["LPR Included", "Yes" if expose_plate else "No (Redacted/Disabled)"])
    ws_summary.append([])
    ws_summary.append(["Vehicle Class", "Count"])
    ws_summary["A7"].font = Font(bold=True)
    ws_summary["B7"].font = Font(bold=True)
    for cls_name in ["car", "truck", "bus", "motorcycle", "bicycle"]:
        ws_summary.append([cls_name, class_counts.get(cls_name, 0)])

    # Sheet 2: Hourly Breakdown
    ws_hourly = wb.create_sheet("Hourly Breakdown")
    headers = ["Hour (UTC)", "Total", "car", "truck", "bus", "motorcycle", "bicycle"]
    ws_hourly.append(headers)
    for cell in ws_hourly[1]:
        cell.font = Font(bold=True)
    for point in hourly.hourly:
        ws_hourly.append(
            [
                point.label,
                point.total,
                point.by_class.get("car", 0),
                point.by_class.get("truck", 0),
                point.by_class.get("bus", 0),
                point.by_class.get("motorcycle", 0),
                point.by_class.get("bicycle", 0),
            ]
        )

    # Sheet 3: Detections
    ws_det = wb.create_sheet("Detections")
    det_headers = [
        "ID",
        "Timestamp (UTC)",
        "Camera",
        "Source Type",
        "Vehicle Class",
        "Confidence",
        "Track ID",
        "Counted Crossing",
    ]
    if expose_plate:
        det_headers.append("Plate Text")
    ws_det.append(det_headers)
    for cell in ws_det[1]:
        cell.font = Font(bold=True)

    for rec in records:
        row = [
            rec.id,
            rec.detected_at.astimezone(timezone.utc).isoformat(),
            rec.camera_key or "upload",
            rec.source_type,
            rec.vehicle_class,
            round(rec.confidence, 4),
            rec.track_id if rec.track_id is not None else "",
            "Yes" if rec.counted_crossing else "No",
        ]
        if expose_plate:
            row.append(rec.plate_text or "")
        ws_det.append(row)

    output = io.BytesIO()
    wb.save(output)
    return output.getvalue()
