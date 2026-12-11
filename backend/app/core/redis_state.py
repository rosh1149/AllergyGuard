"""Optional Redis-backed shared state for multi-worker deployments.

When REDIS_URL is unset, AllergyGuard runs cleanly in single-worker in-process mode.
When REDIS_URL is configured, rate limits, login throttling, shared caches, and
cross-worker notifications use Redis with safe namespace isolation and TTLs.
"""

from __future__ import annotations

import json
import logging
import threading
from typing import Any

from app.core.config import get_settings

log = logging.getLogger(__name__)

_LOCK = threading.Lock()
_CLIENT: Any = None
_CLIENT_URL: str = ""


def reset_redis_client() -> None:
    global _CLIENT, _CLIENT_URL
    with _LOCK:
        if _CLIENT is not None:
            try:
                _CLIENT.close()
            except Exception:
                pass
        _CLIENT = None
        _CLIENT_URL = ""


def get_redis():
    """Return a configured Redis client or None if disabled/unavailable."""
    global _CLIENT, _CLIENT_URL
    url = get_settings().redis_url.strip()
    if not url:
        return None
    with _LOCK:
        if _CLIENT is not None and _CLIENT_URL == url:
            return _CLIENT
        try:
            import redis  # type: ignore[import-untyped]
        except ImportError:
            log.warning("REDIS_URL is set but the 'redis' package is not installed; falling back to in-process state.")
            return None
        try:
            _CLIENT = redis.Redis.from_url(
                url,
                decode_responses=True,
                socket_connect_timeout=1.5,
                socket_timeout=1.5,
            )
            _CLIENT_URL = url
            return _CLIENT
        except Exception as exc:
            log.warning("Failed to initialize Redis client (%s); falling back to in-process state.", type(exc).__name__)
            _CLIENT = None
            _CLIENT_URL = ""
            return None


def redis_key(suffix: str) -> str:
    prefix = get_settings().redis_key_prefix.strip() or "ag:"
    return f"{prefix}{suffix}"


def redis_health_check() -> dict[str, Any]:
    url = get_settings().redis_url.strip()
    if not url:
        return {"configured": False, "status": "disabled"}
    client = get_redis()
    if client is None:
        return {"configured": True, "status": "unavailable"}
    try:
        ok = bool(client.ping())
        return {"configured": True, "status": "ok" if ok else "unavailable"}
    except Exception as exc:
        return {"configured": True, "status": "unavailable", "error": type(exc).__name__}


def redis_incr_with_ttl(key: str, window_seconds: int) -> tuple[int, int] | None:
    """Atomically increment a Redis counter and return (count, ttl_seconds), or None if unavailable."""
    client = get_redis()
    if client is None:
        return None
    namespaced = redis_key(key)
    try:
        pipe = client.pipeline()
        pipe.incr(namespaced)
        pipe.ttl(namespaced)
        count, ttl = pipe.execute()
        if ttl is None or ttl < 0:
            client.expire(namespaced, max(1, int(window_seconds)))
            ttl = int(window_seconds)
        return int(count), max(1, int(ttl))
    except Exception as exc:
        log.warning("Redis counter error (%s); using in-process fallback.", type(exc).__name__)
        return None


def redis_cache_get(key: str) -> Any:
    client = get_redis()
    if client is None:
        return None
    try:
        raw = client.get(redis_key(f"cache:{key}"))
        return json.loads(raw) if raw is not None else None
    except Exception:
        return None


def redis_cache_set(key: str, value: Any, ttl_seconds: int) -> bool:
    client = get_redis()
    if client is None or ttl_seconds <= 0:
        return False
    try:
        client.setex(redis_key(f"cache:{key}"), int(ttl_seconds), json.dumps(value, default=str))
        return True
    except Exception:
        return False


def redis_publish(channel: str, message: dict[str, Any]) -> bool:
    """Publish a JSON event to a Redis Pub/Sub channel for multi-worker fanout."""
    client = get_redis()
    if client is None:
        return False
    try:
        client.publish(redis_key(channel), json.dumps(message, default=str))
        return True
    except Exception:
        return False
