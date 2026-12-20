from collections import defaultdict, deque
from threading import Lock
import time
from typing import Deque, Dict, Tuple

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


# (path_prefix, max_requests, window_seconds, bucket_name)
_RATE_RULES: Tuple[Tuple[str, int, int, str], ...] = (
    ("/api/auth/login", 15, 60, "auth_login"),
    ("/api/auth/register", 10, 60, "auth_register"),
    ("/api/auth/rate-limit-probe", 5, 60, "rate_probe"),
    ("/api/analysis/predict", 25, 60, "ml_predict"),
    ("/api/analysis/retrain", 5, 60, "ml_retrain"),
    ("/api/assistant/ask", 20, 60, "assistant"),
    ("/api/crops", 30, 60, "crops"),
    ("/api/history", 40, 60, "history"),
    ("/api/audit", 40, 60, "audit"),
    ("/api/sensors", 120, 60, "sensors"),
    ("/api/recommendations", 40, 60, "recommendations"),
)

_EXEMPT_PATHS = ("/api/health", "/docs", "/openapi.json", "/redoc")


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding window rate limiter keyed by client IP and bucket."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def check(self, key: str, limit: int, window_seconds: int) -> Tuple[bool, int, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
                return False, 0, retry_after
            bucket.append(now)
            remaining = max(0, limit - len(bucket))
            return True, remaining, 0


rate_limiter = SlidingWindowRateLimiter()


def _match_rule(path: str) -> Tuple[int, int, str]:
    for prefix, limit, window, name in _RATE_RULES:
        if path.startswith(prefix):
            return limit, window, name
    return 180, 60, "default"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Applies per-endpoint sliding-window rate limiting returning 429 JSON safely."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if request.method == "OPTIONS" or not path.startswith("/api") or path in _EXEMPT_PATHS:
            return await call_next(request)

        forwarded = request.headers.get("x-forwarded-for")
        client_ip = (
            forwarded.split(",")[0].strip()
            if forwarded
            else (request.client.host if request.client else "unknown")
        )
        limit, window, bucket_name = _match_rule(path)
        key = f"{client_ip}:{bucket_name}"

        allowed, remaining, retry_after = rate_limiter.check(key, limit, window)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": (
                        f"Rate limit exceeded for {bucket_name} "
                        f"({limit} requests per {window}s). Please wait {retry_after}s."
                    ),
                    "retry_after": retry_after,
                    "bucket": bucket_name,
                },
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
