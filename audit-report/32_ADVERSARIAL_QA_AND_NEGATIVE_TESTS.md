# Adversarial QA & Negative Testing Report

**Audit Date:** 2026-12-02  
**Target:** `http://localhost:8000/api` (Live Docker Stack)

---

## 1. Negative, Boundary, & Security Probe Results

| # | Probe Category | Target / Payload | Observed Response | Verdict |
|---|---|---|---|---|
| 1 | Health Check | `GET /api/health` | `200 OK` (`{"status":"ok","database":"ok"}`) | **PASS** |
| 2 | Unauthenticated Community Discovery | `GET /api/community/discovery` | `404 Not Found` (container on Alembic `0004` before rebuild) | **FAIL (Drift / BUG-03)** |
| 3 | Authenticated Customer Community Discovery | `GET /api/community/discovery` | `404 Not Found` (container on Alembic `0004` before rebuild) | **FAIL (Drift / BUG-03)** |
| 4 | Double `/api` Notification Route | `GET /api/api/community/notifications` | `404 Not Found` (matches `sync.tsx` & `NotificationBell.tsx` bug) | **CONFIRMED BUG-01** |
| 5 | IDOR — Owner Cross-Restaurant | Owner -> `GET /api/restaurants/999` | `404 Not Found` | **PASS** |
| 6 | IDOR — Customer Accessing Restaurant Admin | Customer -> `GET /api/restaurants/1` | `404 Not Found` | **PASS** |
| 7 | Privilege Escalation — Customer to Admin | Customer -> `GET /api/admin/metrics` | `403 Forbidden` | **PASS** |
| 8 | IDOR — Customer Assessment Lookup | Customer -> `GET /api/me/assessments/99999` | `404 Not Found` | **PASS** |
| 9 | SQLi / XSS Query String | `GET /api/indian/ingredients?q=' OR 1=1--<script>` | `200 OK` (parameterized query; no SQL error) | **PASS** |
| 10 | Empty Text Validation | `POST /api/analyze/text` with empty text | `422 Unprocessable Entity` | **PASS** |
| 11 | Oversized Text Boundary (>10,000 chars) | `POST /api/analyze/text` with >10,000-char text | `422 Unprocessable Entity` | **PASS** |
| 12 | Invalid Passport Share Token | `GET` invalid passport share token | `404 Not Found` | **PASS** |
| 13 | Non-Existent Dish Lookup | `GET` non-existent dish | `404 Not Found` | **PASS** |
| 14 | Duplicate Community Correction | `hing` / `missing_alias` submitted twice | 1st: `200 OK`, 2nd: `409 Conflict` | **PASS** |

---

## 2. Concurrency Test Results

- **Test:** 8 concurrent `POST /api/analyze/text` requests against `http://localhost:8000/api`.
- **Observed Timings & Errors:**
  - `min`: `230ms`
  - `median`: `355ms`
  - `max`: `398ms`
  - `errors`: `0`

---

## 3. Code-Level Adversarial Findings

1. **Silent Consent Default (`BUG-06`):** `backend/app/api/routes/community.py` line 108 defines `CommunityReportIn.consent_accepted: bool = True`, allowing callers to omit `consent_accepted` and still pass validation as if consent were explicitly granted.
2. **Missing Optimistic Concurrency on Recipe Versions (`BUG-07`):** `backend/app/restaurant/recipes.py::create_version()` updates `is_current=False` across existing versions and inserts a new version without verifying `expected_version`, creating a last-writer-wins race condition under concurrent restaurant edits.
3. **Silent OCR Omission Risk (`BUG-08`):** Inherent limitation where a partial/cropped ingredient photo that still reads `"Ingredients"` with `confidence >= 0.6` can yield `NOT_LISTED_IN_VERIFIED_RECORDS` instead of flagging an incomplete label scan.
4. **Approved Corrections Not Applied (`BUG-05`):** `indian_platform.py::admin_decide_correction` sets `CommunityCorrection.status="approved"` without updating `IndianIngredient` or `IndianDish`.
