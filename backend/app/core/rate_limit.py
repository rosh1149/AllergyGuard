"""Application-level per-user and per-IP rate limiting with optional Redis backing."""

from __future__ import annotations

import threading
import time
from collections import deque

from fastapi import HTTPException, Request, status

from app.core.config import get_settings
from app.core.observability import log_event
from app.core.redis_state import redis_incr_with_ttl

_LOCK = threading.Lock()
_BUCKETS: dict[str, deque[float]] = {}


def client_ip(request: Request) -> str:
    """Resolve client IP safely, honoring X-Forwarded-For only from configured trusted proxies."""
    direct = request.client.host if request.client and request.client.host else "unknown"
    trusted = {p.strip() for p in get_settings().trusted_proxy_ips.split(",") if p.strip()}
    if direct in trusted:
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            parts = [p.strip() for p in xff.split(",") if p.strip()]
            for hop in reversed(parts):
                if hop not in trusted:
                    return hop
            if parts:
                return parts[0]
    return direct


def _check_bucket(key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
    if limit <= 0:
        return True, 0

    redis_res = redis_incr_with_ttl(f"rl:{key}", window_seconds)
    if redis_res is not None:
        count, ttl = redis_res
        if count > limit:
            return False, ttl
        return True, 0

    now = time.monotonic()
    with _LOCK:
        q = _BUCKETS.setdefault(key, deque())
        cutoff = now - window_seconds
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= limit:
            retry_after = max(1, int(q[0] + window_seconds - now) + 1)
            return False, retry_after
        q.append(now)
        if len(_BUCKETS) > 50_000:
            for k in [k for k, dq in _BUCKETS.items() if not dq][:10_000]:
                del _BUCKETS[k]
        return True, 0


def enforce_rate_limit(
    request: Request,
    *,
    user_id: int | None,
    bucket: str,
    limit: int,
    window_seconds: int = 60,
) -> None:
    s = get_settings()
    if not s.rate_limit_enabled:
        return

    ip = client_ip(request)
    keys = [f"{bucket}:ip:{ip}"]
    if user_id is not None:
        keys.append(f"{bucket}:user:{user_id}")

    for k in keys:
        allowed, retry_after = _check_bucket(k, limit, window_seconds)
        if not allowed:
            log_event("rate_limit.exceeded", bucket=bucket, retry_after=retry_after)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please slow down and try again shortly.",
                headers={"Retry-After": str(retry_after)},
            )


def reset_rate_limits() -> None:
    with _LOCK:
        _BUCKETS.clear()
