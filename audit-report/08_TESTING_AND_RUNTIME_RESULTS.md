# 08 — Testing & Runtime Verification Results

## 1. Environment & Runtime Status
- **Docker Stack (`docker compose ps` on 2026-12-01):**
  - `allergyguard-db-1` (`postgres:16-alpine`): **Up (healthy)** on `:5432`
  - `allergyguard-backend-1` (`python:3.12-slim` + `tesseract-ocr`): **Up** on `:8000`
  - `allergyguard-frontend-1` (`nginx:1.27-alpine`): **Up** on `:8080`
- **Local Host (Windows) Note:** Global Windows Python lacks `pydantic-settings`, `alembic`, `psycopg`, `PyJWT`, `pytesseract`, `zxing-cpp`, and `limits.py` imports POSIX-only `resource`, so native Windows execution without Docker is blocked unless run in WSL/Docker or `limits.py` is guarded.

## 2. Automated Test & Benchmark Execution
| Check | Command | Result | Notes |
|---|---|---|---|
| **Safety Gate & Dev Benchmark** | `docker compose exec -T backend python -m app.evaluation` | **PASS (52/52 checks)** | Ran live in `allergyguard-backend-1` on 2026-12-01 |
| **Pytest Suite (21 files, 265+ tests)** | `docker compose exec -T backend python -m pytest ...` | **BLOCKED (in container)** | `backend/.dockerignore` excludes `tests/` from the Docker image, and host lacks `allergyguard_test` Postgres + `pydantic-settings` |
| **Frontend Typecheck / Build** | `docker compose build` (Nginx image) | **PASS (image built)** | `frontend/Dockerfile` ran `npm ci && npm run build` (`tsc -b && vite build`) cleanly to produce the running container |

## 3. Live API Verification Matrix

| Test ID | Feature | Scenario | Expected | Actual | Status |
|---|---|---|---|---|---|
| API-01 | Health | `GET /api/health` | `200 {"status":"ok","database":"ok"}` | `200` (90 ms) | **PASS** |
| API-02 | Allergens | `GET /api/allergens` & `?jurisdiction=US` | 15 total, 9 US | `200`, 15 & 9 | **PASS** |
| API-03 | Decision Matrix | `GET /api/knowledge/decision-matrix` (unauth) | `200` per `SECURITY.md` | `401` (`200` when auth'd) | **FAIL** |
| API-04 | Auth | `POST /api/auth/login` (customer/owner/admin) | `200` + JWT | `200` (289 ms) | **PASS** |
| API-05 | Text Analysis | Derived allergen (`sodium caseinate` → `milk`) | `milk=PRESENT` in `other_allergens` | `200`, `PRESENT` + path | **PASS** |
| API-06 | Text Analysis | Look-alike (`cocoa butter`) + `May contain peanuts` | `peanuts=POSSIBLE_CROSS_CONTACT`, no milk | `200`, `POSSIBLE_CROSS_CONTACT` | **PASS** |
| API-07 | Text Analysis | Unknown ingredient (`xyzunknown123`) | `UNKNOWN` (`R6`) | `200`, `UNKNOWN` | **PASS** |
| API-08 | Packaged | Invalid barcode `12345` | `UNKNOWN` + limitation | `200`, `UNKNOWN` | **PASS** |
| API-09 | Packaged | Valid barcode `5000159407236` (Mars) | Live OFF lookup, `conf=0.95` | `200`, `Mars`, `PRESENT` | **PASS** |
| API-10 | Restaurant | Registered dish `menu_item_id=1` (Butter Chicken) | Verified recipe assessed | `200`, `PRESENT`, `verified` | **PASS** |
| API-11 | History | `GET /api/me/assessments` | Returns saved checks | `200`, 5+ records | **PASS** |
| API-12 | RBAC | Owner calling `/me/allergy-profile` & `/admin/metrics` | `403 Forbidden` | `403` on both | **PASS** |
| API-13 | Dashboard | Owner `GET /restaurants/1`, `/menu`, `/feedback`, `/review-queue`, `/audit` | `200 OK` | `200` on all 5 | **PASS** |
| API-14 | Admin | Admin `GET /admin/metrics`, `/assessments`, `/audit`, `/sources`, `/review-queue/summary`, `/knowledge/summary`, `/regulatory` | `200 OK` | `200` on all 7 | **PASS** |
| API-15 | OCR Photo Upload | Real food-label photo OCR via `/api/analyze/packaged` | Tesseract extracts text | Not executed with real photo | **NOT VERIFIED** |
| API-16 | Claude AI / Brave | LLM explanation, vision ID, web search fallback | Requires API keys | Keys not configured in `.env` | **BLOCKED** |

## 4. Live Browser UI Verification (`http://localhost:8080`)
Verified via live browser walkthrough across Auth, Customer (7 routes), Owner (8 routes), and Admin (7 routes):
- **Console errors:** `0` | **Failed network requests:** `0` | **All 23 routes loaded (HTTP 200).**
- **Interactive `/check/text` Dry Run:** Submitted `"wheat flour, sodium caseinate, sugar"` (`"Audit Browser Test"`). `POST /api/analyze/text` returned `200`; `ResultView` rendered overall outcome, 7 allergen cards, `"Other allergens found: Cereals containing gluten: present, Milk: present, Wheat: present"`, expandable `"Why: evidence and rules"`, `"Explanation"`, `"Evidence sources (1)"`, `"Processing details"`, `"Limitations"`, and disclaimer.
- **Desktop (`1280x800`):** Clean layout; minor UX gap on `/dashboard/audit` (no empty-state text when 0 rows exist).
- **Mobile (`390x844`):** Customer top nav overflows horizontally; Owner/Admin secondary navs show scrollbars; wide tables on `/admin` and `/admin/traces` cause page-level horizontal overflow that clips stat cards and `Open` buttons.
