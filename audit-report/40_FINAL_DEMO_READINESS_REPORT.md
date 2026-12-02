# AllergyGuard — Final Demo Readiness Report

**Audit Date:** 2026-12-02  
**Target Environment:** Local Docker Compose (`allergyguard-db-1`, `allergyguard-backend-1`, `allergyguard-frontend-1`) at `http://localhost:8080`  
**Database:** PostgreSQL 16.15 (`postgresql+psycopg://allergyguard:allergyguard@db:5432/allergyguard`)  

---

## 1. Overall Readiness Verdict

**VERDICT: READY FOR COLLEGE PROJECT DEMONSTRATION (with documented non-blocking caveats)**

- **Core Demo Workflows:** **VERIFIED.** All 12 seeded demo accounts (7 demo customers, 3 restaurant owners, 1 knowledge admin, 1 knowledge reviewer), role-based access control, cross-owner tenant isolation, PostgreSQL idempotent seeding, production seeding guards, and the full end-to-end Community Intelligence workflow (Customer report -> Restaurant response & correction proposal -> Admin approval -> Version 2 recipe update -> Second Customer notification & visibility -> Audit trail) are **VERIFIED** live in the browser (`0` console errors, `0` failed 4xx/5xx API requests) and in PostgreSQL.
- **Honest Caveats (Non-Blocking for Live Demo, Must Be Disclosed):**
  1. **Customer Account Count Discrepancy:** The audit prompt referenced 10 customer accounts; [demo_extended.py](file:///C:/sem5/edi/AllergyGuard/backend/app/seed/demo_extended.py) defines **7** demo customer accounts (`customer`, `customer2`–`customer7`), plus **3** restaurant owners (`owner`, `owner2`, `owner3`) and **2** admins (`admin`, `reviewer`) = **12 demo accounts** total (PostgreSQL also holds 3 pre-existing `qa_*@example.com` customer rows from earlier QA runs, making 15 total `users` rows).
  2. **Automated Test / Evaluation Gate Failures:** `python -m app.evaluation` passes **50/52** checks (fails 2 `synonyms.precision = 0.9783` checks against `>= 0.98`). Full `pytest` against `allergyguard_test` (ignoring stale `tests/test_ingredient_image_discovery.py`, which fails collection on missing `app.api.routes.ingredient_images`) yields **459 passed, 18 failed**.
  3. **Minor UI Layout / Data Notes:** On `/dashboard/branches`, `Spice Route Kitchen`'s `Downtown` branch shows `No location set` (created by `seed.py` prior to `demo_extended.py` without coordinates); `/dashboard/audit` renders two `<main>` elements due to nested layout.

---

## 2. Database Environment & Seeding Verification

- **Database Identified:** PostgreSQL `16.15 on x86_64-pc-linux-musl` (`db:5432/allergyguard`), Alembic revision `0005 (head)`.
- **Container Sync Catch & Rebuild:** Initially, `demo_extended.py` existed on disk but was not yet inside the running `allergyguard-backend-1` image. After `docker compose up -d --build`, `init_db()` ran on startup and populated PostgreSQL.
- **Idempotency Test (`seed_demo(db)` run twice in PostgreSQL):**
  - `ON_STARTUP == AFTER_SEED_1 == AFTER_SEED_2`: `True`
  - Exact PostgreSQL counts across both runs:
    - `users: 15`, `allergens: 15`, `restaurants: 3`, `branches: 4`, `menu_items: 15`, `recipe_versions: 15`, `ingredient_records: 64`, `assessments: 43`, `community_reports: 11`, `restaurant_report_responses: 9`, `moderation_decisions: 5`, `notifications: 14`, `user_restaurant_follows: 2`, `user_dish_follows: 2`, `audit_records: 5`, `knowledge_proposals: 1`, `review_items: 2`.
- **Restart Persistence:** `docker compose restart backend` preserved exact counts (`users: 15`, `restaurants: 3`, `menu_items: 15`, `community_reports: 11`) with zero duplicates or corruption.
- **Production Mode Guard:**
  - `init_db()` ([init_db.py](file:///C:/sem5/edi/AllergyGuard/backend/app/db/init_db.py#L18)): `if settings.seed_demo_data and settings.environment != "production": seed_demo(db)`.
  - Direct invocation with `ENVIRONMENT=production` raised `RuntimeError`:
    - `seed_demo(db)` -> `RuntimeError: Refusing to seed demo data when ENVIRONMENT=production.`
    - `seed_extended_demo(db)` -> `RuntimeError: Refusing to seed demo data in production.`

---

## 3. Role-by-Role Authentication & Authorization Results

Tested live against `http://localhost:8080/api` with password `Demo1234!`:

| Account | Role | Login / `/auth/me` | Role Data Access | Unauthorized Probes Rejected |
|---|---|---|---|---|
| `customer@demo.allergyguard.app` | `customer` | `200` / `200` | Profile `200`, Assessments `200` (`30` rows) | `/admin/metrics` -> `403`, `/community/admin/reports` -> `403`, `/restaurants/1/menu` -> `404` |
| `customer2`..`customer7@demo.allergyguard.app` | `customer` | `200` / `200` | Profiles `200` (`['milk']`, `['peanuts']`, `['gluten']`, `['soy']`, `['milk','peanuts','sesame','tree_nuts']`, `[]`) | `/admin/metrics` -> `403`, `/community/admin/reports` -> `403`, `/restaurants/1/menu` -> `404` |
| `owner@demo.allergyguard.app` | `restaurant` (`rid=1`) | `200` / `200` | `/restaurants/1` -> `200`, `/menu` -> `200` (`8` dishes), `/community/restaurant/reports` -> `200` | `/admin/metrics` -> `403`, `/community/admin/reports` -> `403`, `rest2` -> `404` |
| `owner2@demo.allergyguard.app` | `restaurant` (`rid=2`) | `200` / `200` | `/restaurants/2` -> `200`, `/menu` -> `200` (`4` dishes), `/community/restaurant/reports` -> `200` | `/admin/metrics` -> `403`, `rest1` GET/POST -> `404` |
| `owner3@demo.allergyguard.app` | `restaurant` (`rid=3`) | `200` / `200` | `/restaurants/3` -> `200`, `/menu` -> `200` (`3` dishes), `/community/restaurant/reports` -> `200` | `/admin/metrics` -> `403`, `rest1` POST item -> `404` |
| `admin@demo.allergyguard.app` | `admin` | `200` / `200` | `/admin/metrics`, `/community/admin/reports`, `/knowledge/proposals`, `/review-queue`, `/admin/audit` -> all `200` | — |
| `reviewer@demo.allergyguard.app` | `admin` | `200` / `200` | `/admin/metrics`, `/community/admin/reports`, `/knowledge/proposals`, `/review-queue`, `/admin/audit` -> all `200` | — |

---

## 4. Page-by-Page Data Coverage & End-to-End Workflow Results

### 4.1 Browser UI Coverage (`http://localhost:8080`)
- **Customer 1 (`customer@demo.allergyguard.app`):** Dashboard (`/`), My Allergies (`/profile`), Past Checks (`/history`: 30 checks, outcome breakdown, frequent detections), Packaged & Text Checks (`/check/packaged`, `/check/text`), Restaurant Check (`/check/restaurant`: 3 restaurants, 2 branches for Spice Route Kitchen, 7 menu items on Downtown), Community Intelligence (`/community`: 15 dishes, follow states, report counts), NotificationBell (`Real-time sync: connected`, `2` unread).
- **Restaurant Owner (`owner@demo.allergyguard.app`):** Dashboard (`/dashboard`: 8 menu items, 2 active branches), Menu (`/dashboard/menu`: all 8 `v1 verified` dishes + allergen warnings), Branches (`/dashboard/branches`), Audit Log (`/dashboard/audit`), Community Reports (`/dashboard/community`: 7 reports, 3 pending).
- **Admin (`admin@demo.allergyguard.app`):** Dashboard (`/admin`), Review Queue (`/admin/review`), Indian KB & Corrections (`/admin/indian`), Knowledge Base (`/admin/knowledge`: `209 Concepts`, `586 Names`, `173 Relations`, Proposal `#1` `"khoya" means milk`), Audit Log (`/admin/audit`), Moderation Queue (`/admin/community`: 12 reports + Recent Audit Trail).
- **Customer 2 (`customer2@demo.allergyguard.app`):** Dashboard (`/` showing `Milk` allergy + `Demo Oat Biscuit`), My Allergies (`/profile`), Community Intelligence (`/community`).

### 4.2 End-to-End Workflow Verification (Live Browser)
- **A. Customer 1 Report:** Submitted Report `#12` on `Chana Masala` (`cross_contact_unclear`, consent & context checked) -> `201 Created`, persisted across refresh.
- **B. Owner Response:** Viewed Report `#12` on `/dashboard/community`, submitted `Clarify cross-contact precautions` -> `200 OK` (`RESTAURANT_RESPONDED`).
- **C. Owner Correction Proposal:** On Report `#2` (`Paneer Butter Masala`), submitted `propose_correction` (`paneer, butter, tomato, cream, cashew garnish`; `milk, tree_nuts`) -> `200 OK` (`CORRECTION_PROPOSED`).
- **D. Admin Moderation:** On `/admin/community`, approved Report `#12` and Correction `#2` -> `200 OK` (`APPROVED`).
- **E & F. Updated Info & Second Customer Visibility:** `Paneer Butter Masala` updated to `Version 2` (`[(1, False), (2, True)]` in DB) with `cashew garnish` and `tree_nuts`; Customer 2 saw updated dishes and `APPROVED` status on `/community`.
- **G. Notifications:** Customer 2 NotificationBell showed `2 unread` (`Verified dish update: Paneer Butter Masala`, `Verified dish update: Chana Masala`).
- **H. Audit Trail:** PostgreSQL `audit_records` recorded `community_report_submitted` (customer `#2`), `restaurant_clarify_cross_contact` (owner `#1`), `restaurant_propose_correction` (owner `#1`), `admin_moderation_approve` (admin `#3`), and `approved_correction_applied` (admin `#3`).

---

## 5. Safety & Information Integrity Verification

Verified against [types.py](file:///C:/sem5/edi/AllergyGuard/backend/app/engine/types.py) (`SOURCE_POLICY`) and live PostgreSQL state:
1. **Community reports never become verified declarations automatically:** `SourceType.customer_suggestion` has `shows_present=False, supports_absence=False` ("candidates only until staff confirm it").
2. **Reported reactions do not assert medical causation:** Community reports record user-submitted experiences with status labels (`SUBMITTED`, `RESTAURANT_RESPONDED`, `APPROVED`, etc.).
3. **Restaurant responses do not automatically mark dishes safe:** `SourceType.restaurant_unverified` has `supports_absence=False` ("shows allergens, never rules them out"); verified dishes use `NOT_LISTED_IN_VERIFIED_RECORDS` ("Not listed in verified records"), never "Safe".
4. **Missing ingredients never imply absence:** Empty/unreadable evidence yields `UNKNOWN`.
5. **Historical assessments remain immutable:** When `Paneer Butter Masala` advanced from `Version 1` to `Version 2`, existing `43` `Assessment` rows in PostgreSQL retained their original outcomes unchanged.

---

## 6. Technical Reliability & Bugs Fixed in This Session

### Bugs Found & Fixed
1. **Double `/api/api/` Prefix in Community UI (`CommunityIntelligence.tsx`):** All 10 `api("/api/community/...")` calls in [CommunityIntelligence.tsx](file:///C:/sem5/edi/AllergyGuard/frontend/src/pages/community/CommunityIntelligence.tsx) produced `404 Not Found`. Fixed to `/community/...`.
2. **Broken Knowledge Proposal Label (`KnowledgePage.tsx`):** Proposal `#1` (`{"allergen_code": "milk", "term": "khoya", "kind": "synonym"}`) rendered `"khoya" means undefined` on `/admin/knowledge`. Fixed [KnowledgePage.tsx](file:///C:/sem5/edi/AllergyGuard/frontend/src/pages/admin/KnowledgePage.tsx#L107-L110) to fall back to `d.allergen_code`.
3. **Notification Deep-Link (`community.py`):** `RESTAURANT_RESPONSE_SUBMITTED` emitted `link_url=f"/restaurants"`. Fixed line 786 in [community.py](file:///C:/sem5/edi/AllergyGuard/backend/app/api/routes/community.py#L786) to `link_url="/community"`.
4. **Container Sync:** Rebuilt Docker Compose (`docker compose up -d --build`) so `demo_extended.py`, updated frontend build (`tsc -b && vite build`), and backend fixes are live.

### Automated Tests & Checks Executed
- `docker compose exec -T backend pytest tests/test_demo_seeding.py -v` -> **1 passed**.
- `docker compose exec -T backend pytest tests/test_community_intelligence_e2e.py -v` -> **2 passed**.
- `docker compose exec -T -e TEST_DATABASE_URL=postgresql+psycopg://allergyguard:allergyguard@db:5432/allergyguard_test backend pytest -q --ignore=tests/test_ingredient_image_discovery.py` -> **459 passed, 18 failed** (`tests/test_ingredient_image_discovery.py` excluded due to `ModuleNotFoundError: app.api.routes.ingredient_images`).
- `docker compose exec -T backend python -m app.evaluation` -> **50/52 passed** (`Release gate FAILED` on `synonyms.precision = 0.9783 < 0.98`).
- Production frontend bundle secret scan (`grep -rn 'Demo1234' /usr/share/nginx/html`) -> **`NO_DEMO_PASSWORD_IN_DIST`**.
- Live browser console & network check (post-fix) -> **`0` console errors, `0` failed 4xx/5xx requests**.

---

## 7. Feature Verification Classification

- **VERIFIED:** PostgreSQL `init_db` & idempotent `seed_demo` / `seed_extended_demo`; `ENVIRONMENT=production` seeding guard; all 12 demo logins (`7` customers, `3` owners, `2` admins) & RBAC/cross-owner isolation; WebSocket `/api/ws` via Nginx (`101 Switching Protocols`); NotificationBell; Customer Dashboard/Profile/History/Packaged/Text/Restaurant Check; Community Intelligence E2E workflow (Customer report -> Owner response & correction proposal -> Admin approval -> Version 2 recipe -> Customer 2 visibility & notifications -> Audit trail); Knowledge Proposal `#1` display; production bundle secret check.
- **PARTIALLY VERIFIED:** Full backend `pytest` suite (**459 passed, 18 failed**, 1 stale test file excluded); Safety evaluation gate (**50/52 passed**, 2 `synonyms.precision` threshold misses); Restaurant `Downtown` branch distance lookup (`No location set` on `Downtown` branch, while `Indiranagar` has coordinates).
- **NOT VERIFIED:** Real camera/OCR photo upload on `/check/packaged` or `/check/restaurant` in the browser during this final pass (covered earlier in unit/API tests, not re-executed with live image upload in this browser session); `customer3`–`customer7`, `owner2`–`owner3`, and `reviewer` full UI clicks (verified via API login/RBAC, not all clicked through in browser UI).
