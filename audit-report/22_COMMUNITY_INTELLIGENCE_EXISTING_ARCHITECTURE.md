# AllergyGuard Community Intelligence — Existing Architecture Audit (Phase 0)

**Date:** 2026-12-02  
**Repository:** `C:\sem5\edi\AllergyGuard`

---

## 1. Existing Architecture Overview

- **Frontend:** React `19.3.1`, TypeScript `5.9.3`, Vite `7.3.7`, `react-router-dom` `7.18.5` (`frontend/package.json`). Data fetching uses a centralized `api()` wrapper (`frontend/src/api/client.ts`) with JWT stored in `localStorage` (`allergyguard.token`) and React state/context (`DashboardLayout`, `AuthContext`, `I18nContext`). There is no React Query/TanStack Query dependency yet — we can either build a lightweight centralized query-cache + invalidation bus integrated with WebSockets (zero new npm dependency risk) or add `@tanstack/react-query`.
- **Backend:** FastAPI `0.162.0`, SQLAlchemy `2.1.6`, Alembic `1.20.1`, PostgreSQL 16 (`psycopg[binary]`).
- **Authentication & RBAC:** JWT (`PyJWT`) + bcrypt, `UserRole` (`customer`, `restaurant`, `admin`) in `backend/app/models/user.py`, and `RestaurantAccess(MembershipRole)` in `backend/app/api/deps.py`.

---

## 2. Existing Relevant Database Tables (To Reuse, Not Duplicate)

| Table / Model | File | What Already Exists |
| :--- | :--- | :--- |
| `users`, `customer_allergies`, `customer_custom_allergies` | `models/user.py` | Roles (`customer`, `restaurant`, `admin`), active status, allergy profiles. |
| `restaurants`, `restaurant_memberships`, `branches` | `models/restaurant.py` | Multi-tenant restaurants, `owner`/`manager`/`staff` memberships, branches with `city`, `address`, `latitude`/`longitude`. |
| `menu_items`, `recipe_versions`, `ingredient_records`, `allergen_records`, `cross_contact_records` | `models/restaurant.py` | Immutable `RecipeVersion` snapshots (`version_number`, `is_current`, `verification_status`, `change_note`, `cross_contact_reviewed`, `created_by_id`, `verified_by_id`, `verified_at`). |
| `feedback_suggestions`, `audit_records` | `models/feedback.py` | Basic `FeedbackSuggestion` (`unverified`, `clarification_requested`, `confirmed`, `rejected`) and append-only `AuditRecord`. |
| `review_items` | `models/review.py` | Uncertain dish/OCR review queue. |
| `community_corrections` | `models/indian_platform.py` | Ingredient/dish dictionary correction queue (separate from restaurant dish experiences). |

---

## 3. Existing API Endpoints

- **Customer Public Directory & Analysis:** `/api/public/restaurants` (`GET`, `POST /nearby`, `GET /{id}/menu`), `/api/restaurant-analysis` (`POST`), `/api/feedback` (`POST`), `/api/me/feedback` (`GET`, `POST /{id}/clarification`).
- **Restaurant Dashboard:** `/api/restaurants` (`GET`, `PATCH`), `/branches`, `/team`, `/menu` (`GET`, `POST`, `PATCH`, `DELETE`, `POST /{id}/versions`, `POST /{id}/versions/{vid}/verify`), `/feedback` (`GET`, `POST /{id}/decision`), `/audit` (`GET`).
- **Admin:** `/api/admin/metrics`, `/api/admin/assessments`, `/api/admin/audit`, `/api/admin/manufacturer-sites`, plus `/api/knowledge/*` and `/api/review/*`.

---

## 4. Missing Functionality (What Community Intelligence Must Add)

1. **Structured Customer Food Experiences & Rich Report Workflow:**
   - Existing `FeedbackSuggestion` only supports 4 statuses (`unverified`, `clarification_requested`, `confirmed`, `rejected`) and lacks visit date, optional rating, order details, cross-contact discussion flag, consent/visibility controls, supporting evidence attachments, and the 9-state moderation lifecycle (`SUBMITTED` → `UNDER_REVIEW` → `RESTAURANT_RESPONDED` → `CORRECTION_PROPOSED` → `ADMIN_REVIEW_REQUIRED` → `APPROVED` / `REJECTED` / `DISPUTED` → `RESOLVED`).
2. **Separate Restaurant Responses & Admin Moderation Decisions:**
   - Currently `FeedbackSuggestion` mixes decision notes into one row and has no Admin moderation queue for restaurant-proposed dish corrections or disputed customer reports.
3. **Real-Time WebSocket Synchronization & Domain Events:**
   - No WebSocket endpoint, connection manager, room/subscription authorization, or transactional `DomainEvent` outbox exists.
4. **PostgreSQL Notification System & Preferences:**
   - No `notifications` or `notification_preferences` tables or unread count/read-all APIs exist.
5. **Follows / Saved Discovery & Community Insights:**
   - No `user_restaurant_follows` or `user_dish_follows` tables, no public community insights endpoint on `/public/restaurants/{id}/menu/{item_id}/insights`, and no restaurant feedback analytics endpoint.
6. **Optimistic Concurrency & Enhanced Audit Trail:**
   - `MenuItem`/`RecipeVersion` updates need optimistic version checks (`expected_version`) and structured `previous_value` / `new_value` / `user_role` / `reason` / `approval_status` audit logging.

---

## 5. Integration Plan & Compatibility Notes

- **Reuse existing `Restaurant`, `Branch`, `MenuItem`, `RecipeVersion`, `IngredientRecord`, `AllergenRecord`, `CrossContactRecord`, and `AuditRecord` tables** so existing `/api/restaurant-analysis`, `/api/restaurants/*`, and 52-check evaluation gate continue working seamlessly.
- **Additive Alembic Migration `0005_community_intelligence.py`** (down_revision `"0004"`): adds new tables (`community_reports`, `restaurant_report_responses`, `moderation_decisions`, `notifications`, `notification_preferences`, `user_restaurant_follows`, `user_dish_follows`, `domain_events`) and enriches `audit_records` with optional `user_role`, `previous_value`, `new_value`, `reason`, `approval_status`, `related_event_id` columns (all nullable/defaulted for 100% backward compatibility).
- **Frontend Sync Layer:** Build a lightweight, reactive `SyncProvider` + `useQueryCache` + authenticated WebSocket client (`frontend/src/api/sync.tsx`) that automatically invalidates and refetches subscribed queries on WebSocket events and falls back to periodic polling when disconnected.
