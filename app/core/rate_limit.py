"""In-memory sliding-window rate limiter middleware."""

import time
from collections import defaultdict, deque
from threading import Lock
from typing import Deque, Dict

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """Simple per-client sliding-window rate limiter.

    Note: In multi-worker production deployments, replace with a shared
    Redis-backed limiter or reverse-proxy rate limiting (e.g., Nginx/Envoy).
    """

    def __init__(self, app, requests_per_minute: int = 120) -> None:
        super().__init__(app)
        self.requests_per_minute = max(1, requests_per_minute)
        self.window_seconds = 60.0
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = Lock()

    async def dispatch(self, request: Request, call_next):
        # Skip healthcheck and docs from rate limiting
        if request.url.path in {"/health", "/api/v1/health", "/docs", "/openapi.json"}:
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            queue = self._hits[client_ip]
            while queue and queue[0] < cutoff:
                queue.popleft()
            if len(queue) >= self.requests_per_minute:
                retry_after = max(1, int(self.window_seconds - (now - queue[0])))
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "Rate limit exceeded. Please retry later.",
                        "retry_after_seconds": retry_after,
                    },
                    headers={"Retry-After": str(retry_after)},
                )
            queue.append(now)

        return await call_next(request)
