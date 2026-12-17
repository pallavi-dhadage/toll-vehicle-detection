"""Tests for camera stream CRUD, threshold alerts, and authenticated WebSockets."""

from tests.conftest import make_test_jpeg_bytes, signup_and_login


def test_camera_crud_alerts_and_websocket(client):
    token = signup_and_login(client, "cam_admin", "cam@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Reject camera without authorization_confirmed=true
    unauth_cam = client.post(
        "/api/v1/streams",
        headers=headers,
        json={
            "camera_key": "lane-1",
            "name": "Lane 1",
            "stream_url": "rtsp://10.0.0.10:554/live",
            "authorization_confirmed": False,
        },
    )
    assert unauth_cam.status_code == 422

    # Register authorized camera with low threshold (2 vehicles) to test alert trigger
    created = client.post(
        "/api/v1/streams",
        headers=headers,
        json={
            "camera_key": "lane-1",
            "name": "Lane 1 Front",
            "stream_url": "webcam://local-0",
            "location": "North Plaza",
            "angle": "front",
            "alert_threshold_per_hour": 2,
            "authorization_confirmed": True,
        },
    )
    assert created.status_code == 201, created.text

    # Upload 1 image (mock ML detects 2 vehicles -> meets threshold of 2)
    jpg = make_test_jpeg_bytes()
    det = client.post(
        "/api/v1/detections/image?camera_key=lane-1",
        headers=headers,
        files={"file": ("cam1.jpg", jpg, "image/jpeg")},
    )
    assert det.status_code == 200

    # Verify per-camera stats & alert creation
    cam_stats = client.get("/api/v1/analytics/cameras/lane-1", headers=headers)
    assert cam_stats.status_code == 200
    assert cam_stats.json()["threshold_exceeded"] is True

    alerts = client.get("/api/v1/alerts?unacknowledged_only=true", headers=headers)
    assert alerts.status_code == 200
    assert alerts.json()["total"] == 1
    alert_id = alerts.json()["alerts"][0]["id"]

    ack = client.post(f"/api/v1/alerts/{alert_id}/acknowledge", headers=headers)
    assert ack.status_code == 200
    assert ack.json()["acknowledged"] is True

    # Authenticated WebSocket connects and handles ping/pong
    with client.websocket_connect(f"/api/v1/ws/streams/lane-1?token={token}") as ws:
        hello = ws.receive_json()
        assert hello["type"] == "connected"
        ws.send_text("ping")
        pong = ws.receive_json()
        assert pong["type"] == "pong"

    # Delete camera
    deleted = client.delete("/api/v1/streams/lane-1", headers=headers)
    assert deleted.status_code == 204
