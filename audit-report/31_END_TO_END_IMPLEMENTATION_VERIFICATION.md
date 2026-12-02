# End-to-End Implementation Verification

**Audit Date:** 2026-12-02  
**Target:** `C:\sem5\edi\AllergyGuard` (Docker Compose stack: `allergyguard-db-1`, `allergyguard-backend-1`, `allergyguard-frontend-1`)

---

## 1. Runtime & Schema Synchronization Findings (Pre-Remediation)

| Component | Expected on Disk | Observed in Live Container | Status |
|---|---|---|---|
| Backend API Health | `GET /api/health` -> `200 OK` | `{"status":"ok","database":"ok"}` | **PASS** |
| Alembic Migration Head | `0005_community_intelligence` | `0004 (head)` inside `allergyguard-backend-1` | **FAIL (Drift)** |
| Community Intelligence Routes | `backend/app/api/routes/community.py` mounted under `/api/community/*` | `GET /api/community/discovery` -> `404 Not Found` (both unauthenticated and authenticated customer) | **FAIL (Not Deployed)** |
| Notification API Path | `/api/community/notifications` | Frontend (`sync.tsx`, `NotificationBell.tsx`) prepends `/api` via `api("/api/community/...")`, requesting `/api/api/community/notifications` -> `404 Not Found` | **FAIL (BUG-01)** |
| Nginx WebSocket Proxy | `/api/ws` upgraded via HTTP/1.1 `Upgrade` & `Connection "upgrade"` | `frontend/nginx.conf` proxies `location /api/` without `proxy_http_version 1.1`, `Upgrade`, or `Connection "upgrade"` | **FAIL (BUG-02)** |

---

## 2. Verified Workflows (Pre-Remediation Live Stack)

### 2.1 Core Health & Authentication
- `GET http://localhost:8000/api/health` returned `200 OK` with `{"status":"ok","database":"ok"}`.
- Demo role credentials (`customer@demo.allergyguard.app`, `owner@demo.allergyguard.app`, `admin@demo.allergyguard.app`, `reviewer@demo.allergyguard.app` with `Demo1234!`) authenticate against live endpoints and enforce RBAC:
  - Customer -> `GET /api/admin/metrics` -> `403 Forbidden`.
  - Customer -> `GET /api/restaurants/1` -> `404 Not Found`.
  - Owner -> `GET /api/restaurants/999` -> `404 Not Found`.
  - Customer -> `GET /api/me/assessments/99999` -> `404 Not Found`.

### 2.2 Text Ingredient Analysis (`/api/analyze/text`)
- Valid input passes and handles concurrent requests cleanly (8 concurrent `POST /api/analyze/text` requests completed with `0` errors, `min=230ms`, `median=355ms`, `max=398ms`).
- Empty text and payloads exceeding 10,000 characters return `422 Unprocessable Entity`.

### 2.3 Indian Food & Community Corrections (`/api/indian/*`)
- `GET /api/indian/ingredients?q=' OR 1=1--<script>` returned `200 OK` without SQL error or unhandled exception.
- Duplicate community correction submission (`hing`, `missing_alias`) returned `200 OK` on first submission and `409 Conflict` on second submission.
- **Gap (`BUG-05`):** `indian_platform.py::admin_decide_correction` updates `CommunityCorrection.status="approved"` without propagating the approved alias/data into `IndianIngredient` or `IndianDish`.

### 2.4 Allergy Passport & Dish Lookup
- Invalid passport share token returns `404 Not Found`.
- Non-existent dish lookup returns `404 Not Found`.

### 2.5 Community Intelligence & Real-Time Sync (`community.py`, `realtime/manager.py`, `sync.tsx`, `NotificationBell.tsx`)
- **Code on disk vs. running container:** `backend/migrations/versions/0005_community_intelligence.py`, `backend/app/models/community.py`, `backend/app/api/routes/community.py`, `backend/app/realtime/manager.py`, `frontend/src/api/sync.tsx`, `frontend/src/components/NotificationBell.tsx`, and `frontend/src/pages/community/CommunityIntelligence.tsx` exist in the repository, but `allergyguard-backend-1` had not been rebuilt, leaving Alembic at `0004` and all `/api/community/*` endpoints returning `404`.
- **Frontend path bug (`BUG-01`):** `frontend/src/api/sync.tsx` (lines 71, 81, 87) and `frontend/src/components/NotificationBell.tsx` (lines 34, 47) pass `"/api/community/..."` to `api()`, which prepends `/api`, causing `/api/api/community/...` `404`s that are silently caught.
- **Notification link bug (`BUG-04`):** `backend/app/api/routes/community.py` line 889 sets `link_url="/restaurants"`, which does not match a valid customer React route (`/community` or `/check/restaurant`).
- **Consent default bug (`BUG-06`):** `CommunityReportIn.consent_accepted: bool = True` defaults consent to `True` instead of requiring explicit opt-in.
- **Recipe concurrency gap (`BUG-07`):** `backend/app/restaurant/recipes.py::create_version()` sets `is_current=False` across existing versions before inserting `number` without checking `expected_version` for optimistic locking.
