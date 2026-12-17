"""Authenticated WebSocket endpoint for live camera previews and stats."""

from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import get_user_from_token
from app.models.camera import Camera
from app.services.stream_service import stream_hub

router = APIRouter(prefix="/ws", tags=["WebSockets"])


@router.websocket("/streams/{camera_key}")
async def camera_stream_ws(
    websocket: WebSocket,
    camera_key: str,
    token: str = Query(..., description="JWT access token"),
):
    """Authenticate client via JWT query parameter and subscribe to camera updates."""
    db: Session = SessionLocal()
    try:
        try:
            get_user_from_token(token, db)
        except HTTPException:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        camera = db.query(Camera).filter(Camera.camera_key == camera_key).first()
        if camera is None:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    finally:
        db.close()

    await stream_hub.connect(camera_key, websocket)
    stream_hub.start_worker_if_needed(camera)
    await websocket.send_json(
        {"type": "connected", "camera_key": camera_key, "status": "subscribed"}
    )
    try:
        while True:
            # Keep connection alive; handle ping/pong from client
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_json({"type": "pong", "camera_key": camera_key})
    except WebSocketDisconnect:
        stream_hub.disconnect(camera_key, websocket)
