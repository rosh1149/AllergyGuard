# AllergyGuard — Cross-Dashboard Integration & Data Synchronisation Audit

**Audit Scope:** Customer, Restaurant Owner, Administrator, and Knowledge Reviewer dashboards  
**Audit Method:** Source inspection + live 4-role simultaneous Playwright Chrome sessions & HTTP/WebSocket runtime verification against `http://localhost:8080` (`PostgreSQL 16`, `Redis 7`, `FastAPI`, `React 19`).  
**Code Modification Policy:** Analysis and verification only (no application code modified during this audit).

---

## 1. Executive Summary

| Category | Verified Status | Summary |
|---|---|---|
| **Simultaneous 4-role login & session isolation** | **PASS** | All 4 roles (`customer`, `restaurant`, `reviewer`, `admin`) run concurrently in separate browser contexts with isolated JWTs (`token_version` revocation) and user-scoped language preferences. |
| **Role-based access control & privacy isolation** | **PASS** | Cross-role routes return `403`/`404`; cross-customer assessment access returns `404`; private assessments & allergy profiles never leak. |
| **Community Intelligence real-time sync (`community.py`)** | **PASS** | Community reports, owner responses, and `/community/restaurant/menu/{id}/declaration` updates persist to DB, create in-app notifications, and push live WebSocket events across simultaneous sessions. |
| **Owner Recipe Versioning → History Outdated** | **PASS** | `POST /api/restaurants/{rid}/menu/{id}/versions` immediately marks prior Customer History assessments as `outdated: true`. |
| **Owner Recipe Versioning / Legacy Feedback → WS & Notifications** | **GAP** | `restaurants.py` and `feedback.py` do **not** create in-app notifications or broadcast WebSocket events (`ws_manager.broadcast_event`), unlike `community.py`. |
| **Reviewer / Community Sharing → Real-Time Push** | **PARTIAL** | `reviewer.py` and `community_sharing.py` write DB notifications (`create_notification`), but do **not** call `ws_manager.broadcast_event`, so connected clients wait for polling/refresh rather than instant WebSocket push. |
| **Indian KB / Unresolved Review → KB Cache & Version** | **GAP** | `workflow.decide` (`knowledge.py`) bumps `KnowledgeVersion` + calls `reset_knowledge_base_cache()`, whereas `admin_upsert_ingredient` / `admin_decide_correction` (`indian_platform.py`) and `review_unresolved` (`knowledge.py`) do **not** bump `KnowledgeVersion`, leaving engine `_kb` version unchanged. |

---

## 2. Runtime Verification Matrix (Live 4-Role Browser + API Probe)

Executed simultaneously across 4 Playwright Chromium contexts (`customer@demo.allergyguard.app`, `owner@demo.allergyguard.app`, `reviewer@demo.allergyguard.app`, `admin@demo.allergyguard.app`):

| Workflow / Check | Expected Behaviour | Actual Runtime Behaviour | Status |
|---|---|---|---|
| **Simultaneous 4-dashboard login** | All 4 roles authenticate and load their respective dashboards | Loaded `/`, `/dashboard`, `/reviewer`, `/admin` concurrently | **PASS** |
| **RBAC: Customer → `/api/admin/metrics`** | `403 Forbidden` | `403` | **PASS** |
| **RBAC: Customer → `/api/reviewer/tasks`** | `403 Forbidden` | `403` | **PASS** |
| **RBAC: Customer → `/api/restaurants/{rid}/menu`** | `403`/`404` | `404` (membership check) | **PASS** |
| **RBAC: Owner → `/api/admin/metrics`** | `403 Forbidden` | `403` | **PASS** |
| **RBAC: Reviewer → `/api/knowledge/proposals/{id}/decision`** | `403 Forbidden` (Admin only) | `403` | **PASS** |
| **Privacy: Customer B → Customer A assessment** | `404 Not Found` | `404` | **PASS** |
| **Owner `PATCH /api/restaurants/{rid}` → Public Directory** | Updated cuisine visible immediately in `/api/public/restaurants` | `true` (propagated immediately) | **PASS** |
| **Owner `POST /restaurants/{rid}/menu/{id}/versions` → History** | Prior customer assessment flagged `outdated: true` | `true` (propagated immediately) | **PASS** |
| **Owner `POST /restaurants/{rid}/menu/{id}/versions` → WS & Notification** | Followers receive WS event + notification | `ws: false`, `notif: false` | **GAP** |
| **Owner `PUT /community/restaurant/menu/{id}/declaration` → WS & Notification** | Followers receive WS event + notification | `200`, `ws: true`, `notif: true` | **PASS** |
| **Customer `POST /community/reports` → Owner Dashboard + WS** | Visible in `/community/restaurant/reports` + WS push to owner | `201`, `visible: true`, `ws: true` | **PASS** |
| **Owner `POST /community/restaurant/reports/{id}/respond` → Customer WS** | Customer receives WS event + notification | `200`, `ws: true` | **PASS** |
| **Customer `POST /community/contributions` → Reviewer Tasks** | Appears in `GET /api/reviewer/tasks` (`contributions`) | `201`, `visible: true` | **PASS** |
| **Admin `POST /admin/indian/ingredients` → `knowledge_version` bump** | `knowledge_version` increments so engine & History detect change | `false` (`knowledge_version` unchanged) | **GAP** |

---

## 3. Global Propagation vs User-Specific / Private Settings

1. **Must Propagate Globally / Cross-Dashboard:**
   - Restaurant profile & branch changes (`restaurants.py`), menu & recipe versions (`restaurants.py`, `community.py` declarations) → Public Directory, RestaurantCheck, History `outdated` status, and follower notifications.
   - Knowledge Base proposals (`knowledge.py` → `workflow.decide`) → `KnowledgeVersion` increment, engine `_kb` reload across workers (`_kb.version != current`), and History `outdated` status.
   - Community Reports & Responses (`community.py`) and Community Contributions (`community_sharing.py`, `reviewer.py`) → Owner/Reviewer/Admin queues and reporter notifications.
2. **Must Remain User-Specific & Private:**
   - Customer saved allergy profile (`PUT /api/me/allergy-profile`) → propagates across *that customer's* Restaurant/Packaged/Text/Explore/Passport/History freshness checks, never visible to other customers or restaurants.
   - Assessment history (`/api/me/assessments`) → strictly scoped to `customer_id == user.id`.
   - Language preference (`allergyguard.lang.user.<id>` in [I18nContext.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/i18n/I18nContext.tsx)) → isolated per user across login/logout/refresh.
   - Notification preferences (`/api/community/notifications/preferences`) → scoped per user.

---

## 4. Detailed Root Causes of Identified Gaps

1. **Dual Restaurant Recipe/Feedback Pathways (`restaurants.py` & `feedback.py` vs `community.py`):**
   - **Root Cause:** [restaurants.py](file:///c:/sem5/edi/AllergyGuard/backend/app/api/routes/restaurants.py) (`POST /menu/{item_id}/versions`, `POST /menu/{item_id}/versions/{version_id}/verify`, `POST /feedback/{feedback_id}/decision`) and [feedback.py](file:///c:/sem5/edi/AllergyGuard/backend/app/api/routes/feedback.py) (`POST /feedback`) commit DB changes without calling `create_notification()` or `ws_manager.broadcast_event()`. In contrast, [community.py](file:///c:/sem5/edi/AllergyGuard/backend/app/api/routes/community.py) (`PUT /community/restaurant/menu/{id}/declaration`, `POST /community/reports`, `POST .../respond`) emits both.
   - **Impact:** Customers following a restaurant receive real-time WebSocket alerts when an owner edits via the Community Declaration route, but receive *no* notification or WebSocket update when the owner edits via the primary Recipe Editor (`POST /menu/{id}/versions`).
2. **Missing WebSocket Push in Reviewer & Community Sharing Routes:**
   - **Root Cause:** [reviewer.py](file:///c:/sem5/edi/AllergyGuard/backend/app/api/routes/reviewer.py) (lines 191, 250, 308) and [community_sharing.py](file:///c:/sem5/edi/AllergyGuard/backend/app/api/routes/community_sharing.py) (lines 143, 328) insert `Notification` rows via `create_notification()` without calling `ws_manager.broadcast_event()`.
   - **Impact:** Notifications persist in PostgreSQL and appear on refresh or `SyncProvider` polling, but do not trigger instant WebSocket updates in open browser sessions.
3. **Indian KB Updates & Unresolved Ingredient Reviews Do Not Bump `KnowledgeVersion`:**
   - **Root Cause:** [workflow.py](file:///c:/sem5/edi/AllergyGuard/backend/app/knowledge/workflow.py#L241-L249) bumps `KnowledgeVersion` and calls `reset_knowledge_base_cache()`, which also triggers multi-worker reloads via `get_knowledge_base()`'s `_kb.version != current` check in [service.py](file:///c:/sem5/edi/AllergyGuard/backend/app/engine/service.py#L96-L100). However, [indian_platform.py](file:///c:/sem5/edi/AllergyGuard/backend/app/api/routes/indian_platform.py#L651-L695) (`admin_decide_correction`, `admin_upsert_ingredient`) and [knowledge.py](file:///c:/sem5/edi/AllergyGuard/backend/app/api/routes/knowledge.py#L213-L227) (`review_unresolved`) commit without bumping `KnowledgeVersion` or notifying the submitter.
   - **Impact:** Indian ingredient additions/corrections are visible in Explore immediately, but do not increment `knowledge_version` or flag prior assessments as outdated.
4. **In-Memory `ConnectionManager` Multi-Worker Note:**
   - **Root Cause:** [manager.py](file:///c:/sem5/edi/AllergyGuard/backend/app/realtime/manager.py) integrates with Redis Pub/Sub when `REDIS_URL` is configured; in single-worker mode it uses in-memory `_connections`. (Verified working in single-worker Docker stack and Redis Pub/Sub tests.)

---

## 5. Recommended Follow-Up Fixes (Not Yet Applied)

1. Emit `create_notification()` + `ws_manager.broadcast_event()` in `restaurants.py` (`versions`, `verify`, `feedback/decision`) and `feedback.py` using the same helper pattern as `community.py`.
2. Add `ws_manager.broadcast_event()` alongside `create_notification()` in `reviewer.py` and `community_sharing.py`.
3. Bump `KnowledgeVersion` and notify correction submitters in `indian_platform.py` (`admin_upsert_ingredient`, `admin_decide_correction`).
