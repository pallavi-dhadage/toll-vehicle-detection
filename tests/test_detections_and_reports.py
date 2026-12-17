"""Tests for image/batch/ZIP uploads, analytics, and Excel report downloads."""

import io
import zipfile
from datetime import datetime, timezone

from openpyxl import load_workbook

from tests.conftest import make_test_jpeg_bytes, signup_and_login


def test_image_batch_zip_analytics_and_report(client):
    token = signup_and_login(client, "ops_user", "ops@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    jpg_bytes = make_test_jpeg_bytes()

    # 1. Single image upload (mock ML produces 1 car + 1 truck)
    res = client.post(
        "/api/v1/detections/image",
        headers=headers,
        files={"file": ("lane1.jpg", jpg_bytes, "image/jpeg")},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["total_detected"] == 2
    assert body["counts_by_class"] == {"car": 1, "truck": 1}
    assert body["lpr_enabled"] is False
    assert body["annotated_image_base64"]

    # 2. Invalid file extension rejected
    bad_ext = client.post(
        "/api/v1/detections/image",
        headers=headers,
        files={"file": ("script.txt", b"not an image", "text/plain")},
    )
    assert bad_ext.status_code == 400

    # 3. ZIP upload with one valid image and one invalid file
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w") as zf:
        zf.writestr("valid.jpg", jpg_bytes)
        zf.writestr("../escape.jpg", jpg_bytes)
        zf.writestr("notes.txt", b"ignore me")
    zip_res = client.post(
        "/api/v1/detections/zip",
        headers=headers,
        files={"file": ("batch.zip", zip_buf.getvalue(), "application/zip")},
    )
    assert zip_res.status_code == 200, zip_res.text
    assert zip_res.json()["processed_count"] == 1
    assert zip_res.json()["total_vehicles"] == 2

    # 4. Recent detections
    recent = client.get("/api/v1/detections/recent", headers=headers)
    assert recent.status_code == 200
    assert recent.json()["total"] == 4

    # 5. Hourly analytics & heatmap
    today = datetime.now(timezone.utc).date().isoformat()
    hourly = client.get(f"/api/v1/analytics/hourly?target_date={today}", headers=headers)
    assert hourly.status_code == 200
    assert hourly.json()["total_vehicles"] == 4

    heatmap = client.get(
        f"/api/v1/analytics/heatmap?start_date={today}&end_date={today}",
        headers=headers,
    )
    assert heatmap.status_code == 200
    assert len(heatmap.json()["cells"]) == 7 * 24

    # 6. Daily Excel report download
    report = client.get(f"/api/v1/reports/daily?target_date={today}", headers=headers)
    assert report.status_code == 200
    wb = load_workbook(io.BytesIO(report.content))
    assert set(wb.sheetnames) == {"Summary", "Hourly Breakdown", "Detections"}
    assert wb["Summary"]["B4"].value == 4
