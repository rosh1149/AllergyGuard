# 30 — Security and Privacy Audit

## 1. Live Security & IDOR Probes (Executed 2026-12-02 against `http://localhost:8000/api`)

| Probe | Expected | Actual | Result |
|---|---|---|---|
| Unauthenticated `GET /api/me/allergy-profile` | `401` | `401` | **PASS** |
| Customer → `GET /api/restaurants/1` | `404` (hide tenant IDs) | `404` | **PASS** |
| Owner → `GET /api/restaurants/999` | `404` | `404` | **PASS** |
| Customer → `GET /api/admin/metrics` | `403` | `403` | **PASS** |
| Customer → `GET /api/me/assessments/99999` | `404` | `404` | **PASS** |
| SQLi/XSS payload `'?q=' OR 1=1--<script>` on `/indian/ingredients` | Safe parameterized query | `200` (`[]`) | **PASS** |
| Invalid passport share token `GET /api/public/passport/invalid-token-123` | `404` | `404` | **PASS** |
| Empty / >10,000-char `/api/analyze/text` | `422` | `422` | **PASS** |

## 2. Security & Privacy Findings

| ID | Severity | Component | Finding & Evidence | Recommendation |
|---|---|---|---|---|
| **SEC-WS-01** | **P2 (Medium)** | `backend/app/api/routes/community.py:254`, `frontend/src/api/sync.tsx:47` | WebSocket authentication passes the JWT in the URL query string (`?token=<jwt>`). Query strings commonly appear in reverse-proxy/Nginx access logs and browser history. | Prefer WebSocket subprotocol or first-message auth frame (`{"action":"auth","token":...}`), and ensure Nginx does not log query strings on `/api/ws`. |
| **SEC-CONSENT-01** | **P1 (High)** | `backend/app/api/routes/community.py:108` | `CommunityReportIn.consent_accepted: bool = True` defaults to `True`, allowing submissions without explicit user consent. | Require `consent_accepted: bool` (no default) and reject `False` with `422`. |
| **SEC-RATE-01** | **P2 (Medium)** | `frontend/nginx.conf`, `backend/app/api/routes/indian_platform.py` | No rate limiting on `/api/analyze/*`, `/api/auth/register/*`, `/api/public/passport/{token}`, or `/api/indian/corrections`. | Add Nginx `limit_req` zones for auth, analysis, and public passport endpoints. |
| **SEC-MEM-01** | **P2 (Medium)** | `core/throttle.py`, `core/limits.py`, `sources/base.py`, `realtime/manager.py` | Login throttling, image job semaphore, circuit breakers, and WebSocket `ConnectionManager` are process-local in-memory structures. Multi-worker deployments (`--workers > 1`) will not share state. | Use Redis for shared rate limits/breakers/pub-sub when scaling beyond 1 worker. |
| **SEC-JWT-01** | **P3 (Low)** | `core/security.py` | Stateless HS256 JWTs (`24h` expiry) cannot be revoked before expiry on password change or logout. | Add token version / `jti` blocklist if immediate revocation is needed. |
| **SEC-PII-01** | **PASS** | `core/observability.py`, `packaged/images.py` | Photos are never persisted; logs emit event names/counts only; `public/passport/{token}` stores SHA-256 token hash and omits user email/ID. | Verified in code and live logs. |
