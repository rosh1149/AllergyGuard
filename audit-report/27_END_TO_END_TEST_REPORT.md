# End-to-End Test Report — Community Intelligence

**Date:** 2026-12-02  
**Test Suite:** `backend/tests/test_community_intelligence_e2e.py`

---

## 1. Test Coverage & Results

- `test_scenarios_a_through_e_full_cross_role_and_websocket_flow`: **PASSED**
  - **Scenario A:** Admin updates Paneer Butter Masala declaration (v2, verified) → `AuditRecord` created → Restaurant & open Customer B WebSocket receive `DISH_INGREDIENTS_UPDATED`.
  - **Scenario B:** Customer A submits `missing_ingredient` report with private `order_details` and `relevant_allergens` (`share_allergen_context=False`) → Restaurant receives WebSocket `CUSTOMER_REPORT_SUBMITTED` without private fields.
  - **Scenario C:** Restaurant proposes correction (`cashew paste`, `tree_nuts`) → status `CORRECTION_PROPOSED`, original customer report preserved, Customer B WebSocket notified.
  - **Scenario D:** Admin approves correction → v3 verified `RecipeVersion` created, `ModerationDecision` + `AuditRecord` logged, Customer B WebSocket receives `INFORMATION_APPROVED`.
  - **Scenario E:** Customer B views dish insights (sees v3 `tree_nuts` declaration, community experience, restaurant response, redacted private fields), unread notifications, restaurant analytics (`total_reports=1`, `resolved_reports=1`), and admin audit trail.
- `test_scenario_f_security_concurrency_duplicates_and_preferences`: **PASSED**
  - Customer blocked from Admin APIs (`403`).
  - Restaurant Y blocked from modifying Restaurant X (`404`).
  - Duplicate 24h submission blocked (`409`).
  - Concurrent declaration update with stale `expected_version` blocked (`409`).
  - Unauthorized WebSocket room subscriptions (`restaurant:<id>`, `role:admin`) rejected (`forbidden`).
  - Notification preferences (`in_app_enabled=False`) respected.

## 2. Deployment & Environment Notes
- Run Alembic migration `0005` (`alembic upgrade head`) against PostgreSQL before starting the updated backend.
- Run with single Uvicorn worker (`--workers 1`) unless `ConnectionManager` is backed by Redis/Postgres Pub/Sub.
- No new required environment variables (`DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS`, `VITE_API_BASE_URL` are reused).
