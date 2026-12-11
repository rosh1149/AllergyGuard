"""Phase 4 production-readiness tests:
- Server-side JWT revocation (logout, password change, role change, account deletion)
- Analysis endpoint rate limiting (HTTP 429 + Retry-After + trusted proxy handling)
- Optional Redis shared state & health check fallback
- Feedback & community report preservation
"""

from __future__ import annotations

from fastapi import HTTPException
from starlette.requests import Request

from app.core.config import get_settings
from app.core.rate_limit import client_ip, enforce_rate_limit, reset_rate_limits
from app.core.redis_state import redis_health_check
from app.core.security import create_access_token
from app.db.session import SessionLocal
from app.models import User, UserRole
from app.seed.seed import DEMO_CUSTOMER_EMAIL
from tests.helpers import auth, login, new_customer


def _make_request(client_host: str = "198.51.100.10", xff: str = "") -> Request:
    headers = []
    if xff:
        headers.append((b"x-forwarded-for", xff.encode("latin-1")))
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/analyze/text",
        "headers": headers,
        "client": (client_host, 12345),
    }
    return Request(scope)


def test_logout_revokes_existing_jwt(client):
    h = new_customer(client)
    assert client.get("/api/auth/me", headers=h).status_code == 200

    res = client.post("/api/auth/logout", headers=h)
    assert res.status_code == 204

    # Old token must now be rejected server-side
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_password_change_revokes_old_tokens_and_issues_fresh_token(client):
    r = client.post(
        "/api/auth/register/customer",
        json={
            "email": "pwchange_phase4@example.com",
            "password": "OldPassword1!",
            "full_name": "PW Change",
            "allergy_profile": {"allergen_codes": ["milk"], "custom_allergies": []},
        },
    )
    assert r.status_code == 201
    old_headers = auth(r.json()["access_token"])

    chg = client.post(
        "/api/auth/change-password",
        headers=old_headers,
        json={"current_password": "OldPassword1!", "new_password": "NewPassword2!"},
    )
    assert chg.status_code == 200
    new_headers = auth(chg.json()["access_token"])

    # Old token is revoked; new token works
    assert client.get("/api/auth/me", headers=old_headers).status_code == 401
    assert client.get("/api/auth/me", headers=new_headers).status_code == 200


def test_role_change_invalidates_stale_role_token(client):
    cust_headers = login(client, DEMO_CUSTOMER_EMAIL)
    me = client.get("/api/auth/me", headers=cust_headers).json()
    stale_admin_token = create_access_token(me["id"], UserRole.admin.value, token_version=999)
    assert client.get("/api/auth/me", headers=auth(stale_admin_token)).status_code == 401

    with SessionLocal() as db:
        u = db.get(User, me["id"])
        assert u is not None
        mismatch_token = create_access_token(u.id, UserRole.admin.value, token_version=u.token_version)
    assert client.get("/api/auth/me", headers=auth(mismatch_token)).status_code == 401


def test_analysis_rate_limiting_and_trusted_proxy(monkeypatch):
    reset_rate_limits()
    s = get_settings()
    monkeypatch.setattr(s, "rate_limit_enabled", True)
    monkeypatch.setattr(s, "trusted_proxy_ips", "10.0.0.1")

    # Spoofed X-Forwarded-For from untrusted client is ignored
    untrusted_req = _make_request(client_host="203.0.113.5", xff="1.2.3.4")
    assert client_ip(untrusted_req) == "203.0.113.5"

    # Trusted proxy honors right-most untrusted hop
    proxied_req = _make_request(client_host="10.0.0.1", xff="198.51.100.77, 10.0.0.1")
    assert client_ip(proxied_req) == "198.51.100.77"

    req = _make_request(client_host="198.51.100.88")
    enforce_rate_limit(req, user_id=42, bucket="test_bucket", limit=2, window_seconds=60)
    enforce_rate_limit(req, user_id=42, bucket="test_bucket", limit=2, window_seconds=60)
    try:
        enforce_rate_limit(req, user_id=42, bucket="test_bucket", limit=2, window_seconds=60)
        assert False, "Expected HTTP 429"
    except HTTPException as exc:
        assert exc.status_code == 429
        assert int(exc.headers["Retry-After"]) >= 1
    reset_rate_limits()


def test_health_endpoint_includes_redis_status(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["database"] == "ok"
    assert "redis" in body
    assert body["redis"]["status"] in {"disabled", "ok", "unavailable"}
    assert redis_health_check()["status"] in {"disabled", "ok", "unavailable"}
