# AllergyGuard: Phase 2 Audit Report

**Date:** 2026-12-02  
**Target Environment:** `http://localhost:8080` (Docker Nginx + FastAPI + PostgreSQL 16, Alembic `0004`)

---

## 1. Complete Route Inventory & Browser Verification

All **58 route/viewport checks** passed with **0 console errors**, **0 page errors**, **0 5xx API responses**, and **0 horizontal overflow issues**.

| Role / Context | Tested Routes | Verification Method | Result |
|---|---|---|---|
| **Guest** | `/login`, `/signup`, `/signup/restaurant`, plus unauthenticated redirect checks on `/`, `/admin`, `/dashboard` | Playwright browser + screenshots | **PASS** (redirects to `/login`) |
| **Customer** | `/`, `/check/packaged`, `/check/restaurant`, `/check/text`, `/profile`, `/feedback`, `/history`, `/history/:id`, `/explore/ingredients`, `/explore/ingredients/hing`, `/explore/dishes`, `/explore/dishes/misal-pav`, `/tools/hidden-detector`, `/tools/questions`, `/tools/compare`, `/learn`, `/awareness`, `/corrections`, `/passport`, `/guide` | Playwright browser + screenshots + role-guard check on `/admin` & `/dashboard` | **PASS** (20 routes, 0 errors) |
| **Admin** | `/admin`, `/admin/review`, `/admin/knowledge`, `/admin/unresolved`, `/admin/sources`, `/admin/manufacturers`, `/admin/traces`, `/admin/audit`, `/admin/indian` | Playwright browser with `admin@demo.allergyguard.app` | **PASS** (9 routes, 0 errors) |
| **Restaurant** | `/dashboard`, `/dashboard/menu`, `/dashboard/menu/new`, `/dashboard/menu/:itemId`, `/dashboard/feedback`, `/dashboard/review`, `/dashboard/branches`, `/dashboard/team`, `/dashboard/settings`, `/dashboard/audit` | Playwright browser with `owner@demo.allergyguard.app` | **PASS** (10 routes, 0 errors) |

---

## 2. Field-Level Data Traceability & Statistics Verification

- **Customer History Statistics** (`GET /api/indian/history-insights` vs `GET /api/me/assessments?limit=100` vs `/history` DOM):
  - `insights.total_checks` (`14`) === `len(all_assessments)` (`14`) === rendered `.insight-val` (`14`).
  - `sum(insights.by_outcome.values())` (`5 + 3 + 2 + 4 = 14`) === `insights.total_checks`.
  - Visual bars on `/history` (`9` bars rendered) match `by_outcome` and `frequent_allergens`.
- **Admin Monitoring Statistics** (`GET /api/admin/metrics?hours=24` vs `/admin` DOM):
  - `metrics.assessments.total` (`14`) === rendered `.stat .n` (`14`).
  - `Overall outcomes` bars (`4` bars rendered: Present `5 (35.7%)`, Not listed `4 (28.6%)`, Unknown `2 (14.3%)`, Possible cross-contact `3 (21.4%)`) sum to `14`.
- **Allergy Safety Outcomes**:
  - `PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, and `NOT_LISTED_IN_VERIFIED_RECORDS` remain semantically distinct across all 3 languages (`en`, `mr`, `hi`) and never equate missing/unknown data with safe.

---

## 3. Responsive Verification (5 Viewports)

Tested `/`, `/history`, `/explore/ingredients` at `1440×900`, `1280×800`, `768×1024`, `390×844`, and `360×800`, plus `/admin` at `390×844`:
- **Horizontal Overflow (`scrollWidth <= innerWidth + 2`)**: **0 issues** across all tested viewports.
- Screenshots saved in `shots_phase2/`.

---

## 4. Defect Fixed in Phase 2

| Defect | Root Cause | Fix | Verification |
|---|---|---|---|
| Admin Monitoring `System` `.kv` grid rendered key/value pairs inline | `.kv` CSS class was missing from `styles.css` | Added responsive 2-column `.kv` grid (`1fr` below `560px`) in [styles.css](file:///c:/sem5/edi/AllergyGuard/frontend/src/styles.css) | Visually verified in `a01-monitoring.png` and `r-390-admin.png` |

---

## 5. External Validation Still Required (Not Fabricated)

1. **Real-World OCR Validation (`docs/OCR_REAL_WORLD_EVALUATION.md`)**: Requires collecting >= 50 real packaged-food label photographs across curved/glare/low-light conditions, transcribing ground-truth text into `manifest.json`, and running `python -m app.evaluation.ocr_eval <dir>`.
2. **Independent Expert Review (`docs/EXPERT_REVIEW_WORKFLOW.md`)**: Requires an independent food-safety/allergen specialist to review all 255 rows in `docs/expert-review-sheet.csv` and record `yes`/`no` verdicts, followed by `python -m app.evaluation.expert_review`.
