"""Failed-login throttling (Redis-backed when REDIS_URL is set, else in-process)."""

from __future__ import annotations

import threading
import time
from collections import deque

from app.core.config import get_settings
from app.core.redis_state import get_redis, redis_key

_failures: dict[tuple[str, str], deque[float]] = {}
_lock = threading.Lock()


def _window() -> float:
    return get_settings().login_lockout_minutes * 60


def _recent(key, now) -> deque[float]:
    q = _failures.setdefault(key, deque())
    while q and q[0] < now - _window():
        q.popleft()
    return q


def _redis_key(email: str, client: str) -> str:
    return redis_key(f"login_fail:{email.lower()}:{client}")


def locked_for(email: str, client: str) -> int:
    """Seconds until another attempt is allowed (0 = allowed now)."""
    r = get_redis()
    if r is not None:
        try:
            k = _redis_key(email, client)
            count = int(r.get(k) or 0)
            if count >= get_settings().login_max_failures:
                ttl = int(r.ttl(k))
                return max(1, ttl if ttl > 0 else int(_window()))
            return 0
        except Exception:
            pass

    now = time.monotonic()
    with _lock:
        q = _recent((email, client), now)
        if len(q) < get_settings().login_max_failures:
            return 0
        return max(1, int(q[0] + _window() - now))


def record_failure(email: str, client: str) -> None:
    r = get_redis()
    if r is not None:
        try:
            k = _redis_key(email, client)
            pipe = r.pipeline()
            pipe.incr(k)
            pipe.ttl(k)
            _, ttl = pipe.execute()
            if ttl is None or ttl < 0:
                r.expire(k, max(60, int(_window())))
            return
        except Exception:
            pass

    now = time.monotonic()
    with _lock:
        _recent((email, client), now).append(now)
        if len(_failures) > 50_000:  # bound memory
            for k in [k for k, q in _failures.items() if not q][:10_000]:
                del _failures[k]


def clear(email: str, client: str) -> None:
    r = get_redis()
    if r is not None:
        try:
            r.delete(_redis_key(email, client))
        except Exception:
            pass
    with _lock:
        _failures.pop((email, client), None)


def reset_all() -> None:
    with _LOCK_OR_NOOP if False else _lock:
        _failures.clear()
