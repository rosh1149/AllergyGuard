# AllergyGuard Community Intelligence — Implementation Report

**Date:** 2026-12-02  
**Project:** `C:\sem5\edi\AllergyGuard`

---

## 1. Summary

**AllergyGuard Community Intelligence** has been implemented end-to-end across PostgreSQL/SQLAlchemy, Alembic migrations, FastAPI REST + WebSocket APIs, and React/TypeScript frontend dashboards for **Admin**, **Restaurant**, and **Customer** roles.

---

## 2. Implemented Features

1. **Centralized Data & Optimistic Concurrency (`backend/app/community/service.py`)**:
   - Reuses `Restaurant`, `Branch`, `MenuItem`, `RecipeVersion`, `IngredientRecord`, `AllergenRecord`, `CrossContactRecord`, and `AuditRecord`.
   - `create_recipe_version()` preserves immutable historical versions and enforces `expected_version` optimistic concurrency (`409 Conflict` on stale updates).
2. **Role-Based Access Control (`backend/app/api/routes/community.py`)**:
   - Enforced on backend via `CurrentAdmin`, `CurrentCustomer`, and `_restaurant_for_user(db, user, min_role)` (`staff` / `manager` / `owner`).
   - Tenant isolation prevents Restaurant Y from reading or modifying Restaurant X's records.
3. **Customer Community Experiences & Privacy**:
   - `POST /api/community/reports` validates consent, branch ownership, evidence MIME/size (`ALLOWED_EVIDENCE_MIMES`, 5 MB max), and 24-hour `submission_hash` deduplication.
   - Private `order_details` and `relevant_allergens` (when `share_allergen_context=False`) are redacted from public insights and never broadcast via WebSockets.
4. **9-State Report & Moderation Lifecycle**:
   - Enforced via `VALID_REPORT_TRANSITIONS`: `SUBMITTED`, `UNDER_REVIEW`, `RESTAURANT_RESPONDED`, `CORRECTION_PROPOSED`, `ADMIN_REVIEW_REQUIRED`, `APPROVED`, `REJECTED`, `DISPUTED`, `RESOLVED`.
   - Original customer reports are preserved separately from `RestaurantReportResponse` and `ModerationDecision`.
   - Approving a proposed correction creates a new verified `RecipeVersion` used immediately by future dish insights and food assessments.
5. **Real-Time WebSocket Sync & PostgreSQL Notifications**:
   - Authenticated `WS /api/ws` with room authorization (`user:<id>`, `role:admin`, `restaurant:<id>`, `public:restaurant:<id>`, `public:dish:<id>`).
   - `DomainEvent` records are committed before `ws_manager.broadcast_event()` runs.
   - `Notification` & `NotificationPreference` tables back the top-bar `NotificationBell` and `SyncProvider` (with exponential-backoff reconnect and 30s polling fallback).
6. **Frontend Integration (`frontend/src/pages/community/CommunityIntelligence.tsx`, `frontend/src/App.tsx`)**:
   - Customer `/community`, Restaurant `/dashboard/community`, and Admin `/admin/community` views integrated into existing navigation and design system.
