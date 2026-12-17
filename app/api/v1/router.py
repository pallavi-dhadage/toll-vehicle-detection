"""Versioned API v1 router aggregating all endpoint modules."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    alerts,
    analytics,
    auth,
    detections,
    reports,
    streams,
    ws,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(detections.router)
api_router.include_router(analytics.router)
api_router.include_router(reports.router)
api_router.include_router(streams.router)
api_router.include_router(alerts.router)
api_router.include_router(admin.router)
api_router.include_router(ws.router)


@api_router.get("/health", tags=["Health"])
def api_health():
    """API v1 liveness check."""
    return {"status": "ok", "version": "v1"}
