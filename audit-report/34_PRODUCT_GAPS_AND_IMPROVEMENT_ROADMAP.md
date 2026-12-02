# Product Gaps, Feature Necessity & Improvement Roadmap

**Audit Date:** 2026-12-02

---

## 1. Feature Necessity Classification

| Feature Area | Classification | Rationale |
|---|---|---|
| Core Allergen Text & Label Assessment (`assess()`, `R1`–`R6`) | **Essential** | Primary safety engine for ingredient screening. |
| User Allergy Profile & Past Checks History | **Essential** | Personalizes screening and provides auditability of past checks. |
| Role-Based Access Control (Customer, Owner, Reviewer, Admin) | **Essential** | Enforces multi-tenant isolation and moderation boundaries. |
| Indian Ingredient & Dish Alias Intelligence (`/api/indian/*`) | **High-Value Differentiator** | Regional Indian terms (e.g., *hing*, regional grains/spices) are poorly covered by generic Western databases. |
| Allergy Passport (Shareable Profile) | **High-Value Differentiator** | Practical for dining out and emergency/travel communication. |
| Restaurant Recipe Versioning & Declarations | **Useful (Needs Hardening)** | Enables structured kitchen accountability, though needs optimistic locking (`BUG-07`). |
| Community Intelligence, Reports & Real-Time Bell (`community.py`, `NotificationBell.tsx`) | **Useful (Post-Fix)** | Adds crowdsourced signals and live declaration alerts; previously broken by `BUG-01`–`BUG-04`, `BUG-06`. |
| Duplicate Correction Workflow (`indian_platform.py` vs `community.py`) | **Consolidate** | Overlapping moderation queues increase maintenance overhead and leave `BUG-05` unapplied. |

---

## 2. Prioritized Findings & Improvement Roadmap (P0–P3)

### P0 — Critical / Safety & Deployment Blockers
- **`BUG-03` (Deployment Drift):** Running backend container was on Alembic `0004` without `0005_community_intelligence.py` or `community.py`, returning `404` on `/api/community/discovery`. **Remediated in Phase 12 via `docker compose up -d --build`.**
- **`BUG-08` (Inherent Domain Limitation):** Cropped/partial ingredient photos where OCR still reads `"Ingredients"` with `confidence >= 0.6` can return `NOT_LISTED_IN_VERIFIED_RECORDS`. **Roadmap:** Add label completeness / truncation heuristics and stronger visual warning banners on image-based `NOT_LISTED_IN_VERIFIED_RECORDS` results.

### P1 — High-Priority Functional, Data-Integrity & Security Fixes
- **`BUG-01` (Broken Notification API Paths):** `frontend/src/api/sync.tsx` and `frontend/src/components/NotificationBell.tsx` called `api("/api/community/...")`, producing `/api/api/community/...` `404`s. **Remediated in Phase 12.**
- **`BUG-02` (Broken WebSocket Proxying):** `frontend/nginx.conf` lacked `proxy_http_version 1.1`, `Upgrade`, and `Connection "upgrade"` headers for `/api/ws`. **Remediated in Phase 12.**
- **`BUG-06` (Defaulted Consent):** `CommunityReportIn.consent_accepted: bool = True` allowed implicit consent. **Remediated in Phase 12 to require explicit `consent_accepted=True`.**
- **`BUG-05` (Approved Corrections Not Applied):** `indian_platform.py::admin_decide_correction` sets `CommunityCorrection.status="approved"` without updating `IndianIngredient`/`IndianDish`. **Roadmap:** Wire approval transaction to apply validated alias/allergen updates into target tables.
- **`BUG-07` (Recipe Version Race Condition):** `backend/app/restaurant/recipes.py::create_version()` lacks `expected_version` optimistic locking. **Roadmap:** Add `expected_version` check matching `community.py` pattern.

### P2 — Medium-Priority UX, Architecture & Operations
- **`BUG-04` (Broken Notification Deep-Link):** `community.py:889` set `link_url="/restaurants"` instead of `/community`. **Remediated in Phase 12.**
- **WebSocket Scaling:** Replace in-memory `ConnectionManager` (`backend/app/realtime/manager.py`) with Redis pub/sub for multi-worker deployments.
- **WebSocket Token Transport:** Replace `?token=` query-string JWT with short-lived single-use WS tickets so JWTs do not appear in proxy logs.
- **Rate Limiting:** Add per-IP/user rate limits on `/api/analyze/*`, auth, and community submission endpoints.

### P3 — Low-Priority Polish & Cleanup
- **API Contract Integration Tests:** Add automated CI tests checking frontend API paths against FastAPI OpenAPI schema to prevent `/api/api/` regressions.
- **Consolidate Moderation Queues:** Unify Indian ingredient corrections and community reports under a single admin review UX.
- **Demo Account Guardrail:** Gate seeded `Demo1234!` accounts behind an explicit `ENABLE_DEMO_SEED=true` flag so production environments never ship default credentials.
