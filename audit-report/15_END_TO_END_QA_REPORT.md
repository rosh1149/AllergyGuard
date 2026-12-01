# AllergyGuard: Phase 3 End-to-End Quality Assurance Report

**Date:** 2026-12-02  
**Target Environment:** `http://localhost:8080` (Docker Nginx + FastAPI + PostgreSQL 16, Alembic `0004`)

---

## 1. End-to-End User Journey, Failure Recovery & Privacy Results

Executed via automated Playwright QA suite against the live Docker Compose stack using a freshly registered customer (`qa_<ts>@example.com`), verifying database persistence, isolation, failure recovery, and safety semantics:

| # | Scenario | Result | Observed Evidence |
|---|---|---|---|
| 1 | New customer registration & login | **PASS** | Created `qa_<ts>@example.com` with `Peanuts` & `Milk`; redirected to `/`. |
| 2 | Empty history & user isolation | **PASS** | New user sees `No past checks yet` on `/history` (isolated from demo user's 14 checks). |
| 3 | Allergy profile edit & persistence | **PASS** | Added `Sesame` on `/profile`, saved, reloaded page; `Sesame` remained checked. |
| 4 | Packaged OCR → 1-click edit & re-check | **PASS** | Uploaded label image, extracted ingredients via Tesseract OCR, clicked `Edit extracted text & re-check` → `/check/text` pre-filled. |
| 5 | Invalid/corrupt image upload recovery | **PASS** | Uploaded invalid `.jpg` bytes; backend returned `422`, UI displayed `.alert.error` cleanly and preserved typed product name (`My Snack`). |
| 6 | Blank/unreadable label safety | **PASS** | Uploaded blank white image; result verdict returned `o-UNKNOWN` (never `safe` or `NOT_LISTED`). |
| 7 | Large 40-ingredient list performance | **PASS** | Submitted 40-item ingredient list on `/check/text`; completed in `0.24s` with `0` errors. |
| 8 | Restaurant pin, branch/dish check & Marathi server card | **PASS** | Pinned `Spice Route Kitchen`, reloaded, selected `Main: Butter Chicken` (`PRESENT`), opened inline Server Allergy Card in Marathi (`अन्न ॲलर्जी कार्ड`). |
| 9 | Allergy Passport public share & privacy | **PASS** | Enabled consent, created 24h share link, opened in unauthenticated browser context; rendered `Peanuts` without exposing `qa_<ts>@example.com` or history. |
| 10 | Indian Dictionary & Hidden Detector | **PASS** | Inspected `/explore/ingredients/hing` and traced `sodium caseinate, besan, hing` on `/tools/hidden-detector`. |
| 11 | Tampered/expired JWT recovery & re-login | **PASS** | Replaced JWT with tampered string; `/history` redirected cleanly to `/login`; re-login restored saved history. |
| 12 | Keyboard Tab focus navigation | **PASS** | Verified `Tab` moves focus to interactive controls (`document.activeElement !== document.body`). |

**Browser Console & Server Health:**
- `0` uncaught `pageerror` exceptions.
- `0` HTTP `5xx` responses.
- The only 2 `4xx` console entries (`422` and `401`) were intentionally triggered by Scenarios 5 and 11.

---

## 2. Backend & Build Verification

- **Frontend TypeScript & Production Build**: `cd frontend; npm run build` (`tsc -b && vite build`) — **PASSED** (80 modules, 0 TypeScript errors).
- **Safety Evaluation Gate**: `docker compose run --rm backend python -m app.evaluation` — **52/52 checks passed**.
- **Backend Security, 3.0 & Stage 2 Tests**: `pytest tests/test_security.py tests/test_indian_platform.py tests/test_stage2.py -q` — **33 passed**.
- **Docker Compose**: `allergyguard-db-1`, `allergyguard-backend-1`, `allergyguard-frontend-1` running cleanly on `http://localhost:8080`.
