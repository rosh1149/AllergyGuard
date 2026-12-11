# AllergyGuard — Customer Portal Test Results

## 1. Automated Backend Test Suite (Docker PostgreSQL 16 + Tesseract 5.5.0)
- **Command:** `docker compose -f docker-compose.test.yml run --rm test-runner sh -c "python -m pytest -q && python -m app.evaluation"`
- **Result:** **559 passed, 3 warnings in 202.02s (0:03:22)**
- **Safety Release Gate:** **PASSED — 52/52 checks passed.**
- **New Regression Suite:** [test_customer_portal_audit.py](file:///c:/sem5/edi/AllergyGuard/backend/tests/test_customer_portal_audit.py) (3 passed in 8.34s):
  - `test_text_analysis_uses_fast_deterministic_explanation_by_default` — PASSED
  - `test_unregistered_restaurant_check_any_dish_optional_name_and_known_ingredients` — PASSED (`Paneer Butter Masala` + `cashew paste garnish` -> `tree_nuts: PRESENT`)
  - `test_history_marks_assessment_outdated_when_allergy_profile_changes` — PASSED

## 2. Frontend TypeScript & Production Build
- **Command:** `cd frontend; npm run typecheck; npm run build`
- **Result:** **PASSED** (`tsc -b` 0 errors, `vite build` 86 modules transformed in 4.13s).

## 3. Live Browser End-to-End Verification (Playwright + Google Chrome)
- **Command:** `node frontend/e2e/customer_portal_e2e.cjs` against live Docker Compose stack (`http://localhost:8080`)
- **Result:** **PASSED (0 console errors, 0 page errors, 0 HTTP 404s)**
- **Verified Flows:**
  1. Customer registration + Home Dashboard active allergies display
  2. Restaurant `Check any dish` without restaurant name (`Paneer Butter Masala` + `cashew paste garnish`) + inline Server Allergy Card
  3. Packaged Food -> `"Or enter ingredients manually"` navigation to `/check/text`
  4. My Allergies profile update -> History `/history` automatically flags prior check as `Outdated` and displays readable `Tree nuts (1), Milk (1)`
  5. Account & Settings (`/account`) password change -> JWT rotated and prior sessions revoked
  6. Mobile viewport (`390x844`) rendering without JS errors
