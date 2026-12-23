import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Thread-safe sliding-window per-IP rate limiter."""

    def __init__(self, app):
        super().__init__(app)
        self._buckets: dict[str, deque] = defaultdict(deque)
        self._lock = Lock()

    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/health", "/api/v1/health", "/docs", "/openapi.json", "/redoc"):
            return await call_next(request)

        settings = get_settings()
        limit = max(30, settings.RATE_LIMIT_PER_MINUTE)
        window = 60.0
        now = time.monotonic()

        client_ip = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (
            request.client.host if request.client else "unknown"
        )
        # Stricter limit for auth and AI endpoints
        is_sensitive = request.url.path.startswith("/api/v1/auth/") or request.url.path.startswith("/api/v1/ai/")
        key = f"{client_ip}:{'sensitive' if is_sensitive else 'general'}"
        effective_limit = min(limit, 40) if is_sensitive else limit

        with self._lock:
            dq = self._buckets[key]
            while dq and now - dq[0] > window:
                dq.popleft()
            if len(dq) >= effective_limit:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded. Please try again shortly."},
                    headers={"Retry-After": "60"},
                )
            dq.append(now)

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response
