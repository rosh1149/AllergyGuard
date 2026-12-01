# 10 — Implementation Gap Analysis

## A. Mandatory Project Requirements Gaps
1. **Public Decision Matrix Endpoint (`REQ-14`):** `SECURITY.md` states `GET /api/knowledge/decision-matrix` works without signing in, but `backend/app/api/routes/knowledge.py:45-46` enforces `_: CurrentUser`, returning `401` to anonymous callers.
   - *Complexity:* Low | *Priority:* **P1**
2. **Real-Photo OCR Validation:** Tesseract OCR is wired in `app/packaged/ocr.py` and tested on synthetic images, but has **no real-world photo evaluation** (50+ real labels across glare/curved/low-light conditions).
   - *Complexity:* Medium | *Priority:* **P1**

## B. Research Requirements Gaps
1. **Independent Expert Review:** All 372 development and 121 held-out cases were labeled by the developer; `docs/expert-review-sheet.csv` (255 rows) has no external reviewer verdicts.
   - *Complexity:* Medium (domain review) | *Priority:* **P1**
2. **India FSSAI Regulation Verification:** `regulatory_lists` (`IN`) is explicitly marked `unverified` in the database because the gazetted FSSAI text was not consulted.
   - *Complexity:* Low | *Priority:* **P2**
3. **Post-Stage-5 Unseen Held-Out Set:** The frozen held-out set was spent on 2026-10-31; Stage 5 knowledge fixes (breadcrumbs→wheat, lemongrass, rice noodles, maize starch, `q→g`) are only verified on new development cases.
   - *Complexity:* Medium | *Priority:* **P2**

## C. Technical, Security & Portability Gaps
1. **Windows Native Portability (`backend/app/core/limits.py:13`):** Unconditional `import resource` fails on Windows (`ModuleNotFoundError`), blocking native non-Docker backend runs on Windows.
   - *Complexity:* Low | *Priority:* **P1**
2. **Process-Local State (`throttle.py`, `limits.py`, `sources/base.py`):** Login lockout, image job semaphore, and circuit breakers are in-memory per worker; multi-worker production deployments need Redis or shared state.
   - *Complexity:* Medium | *Priority:* **P2**
3. **Analysis Rate Limiting & Token Revocation:** No rate limiting on `/api/analyze/*` or `/api/auth/register/*`; no JWT revocation before 24h expiry.
   - *Complexity:* Low–Medium | *Priority:* **P2**
4. **Mobile (`390x844`) Responsive Overflow & Empty State (`UI-01`):** Customer top nav overflows horizontally, and wide tables on `/admin` and `/admin/traces` lack `overflow-x: auto` wrappers, clipping stat cards and buttons at 390px; `/dashboard/audit` lacks an empty-state message when 0 rows exist.
   - *Complexity:* Low | *Priority:* **P2**

## D. Optional / Environment-Blocked Features
1. **Claude LLM Explanation, Vision ID & Public Recipe Web Search:** Fully coded (`explain.py`, `packaged/vision.py`, `restaurant/vision.py`, `restaurant/fallback.py`), but blocked without `ANTHROPIC_API_KEY`.
2. **Brave Web Search Adapter:** Fully coded (`sources/web.py`), but disabled without `WEB_SEARCH_PROVIDER=brave` + `WEB_SEARCH_API_KEY`.
3. **Pytest Inside Docker Container:** `backend/.dockerignore` excludes `tests/`, so CI runs `pytest` on GitHub Actions rather than inside the built Docker image.
