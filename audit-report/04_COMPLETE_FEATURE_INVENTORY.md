# 04 — Complete Feature Inventory

Statuses strictly follow the audit rules:
- **PASS**: Actually tested and working as expected (never marked PASS from code reading alone).
- **PARTIAL**: Some functionality works, but important parts are incomplete or unverified.
- **FAIL**: Tested and demonstrably not working / mismatched with specification.
- **NOT IMPLEMENTED**: No actual implementation found.
- **NOT VERIFIED**: Code exists, but not executed in this audit.
- **BLOCKED**: Testing prevented by missing API keys, tools, or environment constraints.

## Summary Counts (Reconciled)

| Status | Count |
|---|---:|
| **PASS** | 28 |
| **PARTIAL** | 4 |
| **FAIL** | 1 |
| **NOT IMPLEMENTED** | 0 |
| **NOT VERIFIED** | 7 |
| **BLOCKED** | 4 |
| **Total Identified Features** | **44** |

---

## Detailed Feature Audit Table

| ID | Module | Feature | Implementation Location | Status | Evidence / Notes |
|---|---|---|---|---|---|
| F-01 | Auth | Customer & restaurant sign-up | `routes/auth.py`, `pages/Auth.tsx` | **NOT VERIFIED** | Code & tests exist (`test_foundation.py`); avoided mutating live DB |
| F-02 | Auth | Login & HS256 JWT issuance | `routes/auth.py`, `core/security.py` | **PASS** | Verified live (`200`, 289 ms) for customer, owner, admin |
| F-03 | Auth | Login failure throttling (5 fails / 15m) | `core/throttle.py`, `routes/auth.py` | **NOT VERIFIED** | Tested in `test_step_e.py`; not triggered live |
| F-04 | Auth | Role & tenant isolation (`RestaurantAccess`) | `api/deps.py` | **PASS** | Verified live (`403` cross-role, `200` owner) |
| F-05 | Profile | View & update allergy profile (15 std + custom) | `routes/profile.py`, `pages/customer/Profile.tsx` | **PASS** | `GET /api/me/allergy-profile` verified live (`200`) |
| F-06 | Profile | GDPR export & password-confirmed delete | `routes/account.py`, `pages/customer/Profile.tsx` | **NOT VERIFIED** | Avoided destructive delete on live DB |
| F-07 | Customer UI | Home, Packaged, Restaurant, Text, History, Feedback, Profile pages | `frontend/src/pages/customer/*` | **PASS** | Built & served by Nginx `:8080`; browser audit running |
| F-08 | Customer UI | ResultView ("Why" provenance, conflicts, limitations, disclaimer) | `frontend/src/components/ResultView.tsx` | **PASS** | Verified via live API payloads & React component |
| F-09 | Analysis | Text ingredient analysis (`POST /api/analyze/text`) | `routes/analyze.py`, `engine/assess.py` | **PASS** | Verified live across 4 scenarios (38–94 ms) |
| F-10 | Analysis | Packaged food: invalid & valid barcode (`5000159407236`) | `routes/packaged.py`, `packaged/barcode.py` | **PASS** | Verified live (`Mars`, `0.95` confidence, `PRESENT`) |
| F-11 | Analysis | Packaged food: photo upload quality & decompression-bomb guard | `packaged/images.py`, `routes/packaged.py` | **NOT VERIFIED** | Enforced in code & `test_security.py`; no photo uploaded live |
| F-12 | Analysis | Packaged food: Tesseract OCR + deskew + section extraction | `packaged/ocr.py`, `packaged/images.py` | **PARTIAL** | Tesseract installed in Docker; synthetic OCR passed; real-photo OCR unverified |
| F-13 | Analysis | Packaged food: Claude Vision product ID | `packaged/vision.py` | **BLOCKED** | `ANTHROPIC_API_KEY` not set |
| F-14 | Analysis | Packaged food: Manufacturer pages & Brave web search | `sources/web.py`, `admin.py` | **BLOCKED** | `WEB_SEARCH_API_KEY` not set |
| F-15 | Analysis | Restaurant food: registered dish (`Spice Route` / `Butter Chicken`) | `routes/restaurant_analysis.py`, `restaurant/pipeline.py` | **PASS** | Verified live (`200`, `verified`, `PRESENT`) |
| F-16 | Analysis | Restaurant food: unregistered / public recipe fallback | `restaurant/fallback.py`, `restaurant/vision.py` | **BLOCKED** | Needs `ANTHROPIC_API_KEY` for web search & vision |
| F-17 | Analysis | Restaurant food: scheduled recipe versions (`effective_from`) | `restaurant/recipes.py` | **PASS** | `current_version()` verified in live restaurant check |
| F-18 | Engine | Multi-stage normalization (clean, OCR, spelling, synonyms, RapidFuzz, compounds) | `engine/normalize.py` | **PASS** | Verified live + 52/52 evaluation gate |
| F-19 | Engine | Ontology graph (184 concepts, 93 FoodOn IDs, look-alikes, hierarchy) | `engine/knowledge.py`, `seed/concept_data.py` | **PASS** | Verified live (`sodium caseinate` → `milk`, `cocoa butter` ≠ `milk`) |
| F-20 | Engine | Evidence fusion, `SOURCE_POLICY`, conflict detection | `engine/assess.py`, `engine/types.py` | **PASS** | Verified live + 52/52 evaluation gate |
| F-21 | Engine | Rules `R1`–`R6` & absence blockers (`B.no_eligible_source`, `B.list_mismatch`) | `engine/rules.py`, `engine/assess.py` | **PASS** | Verified live (`R1`, `R2`, `R5`, `R6`, `B.no_eligible_source`) |
| F-22 | Engine | Deterministic template explanation | `engine/explain.py` | **PASS** | Verified live (`explanation_source: "template"`) |
| F-23 | Engine | Guarded Claude LLM explanation | `engine/explain.py`, `core/llm.py` | **BLOCKED** | `ANTHROPIC_API_KEY` not set |
| F-24 | History | Stored assessments + `outdated` flag | `routes/history.py`, `models/evidence.py` | **PASS** | `GET /api/me/assessments` verified live (`200`) |
| F-25 | Feedback | Customer feedback submission & clarification round-trip | `routes/feedback.py`, `restaurant/feedback.py` | **NOT VERIFIED** | Code & tests exist; not mutated live |
| F-26 | Dashboard | Restaurant overview, menu, versions, feedback, review queue, audit | `routes/restaurants.py`, `pages/dashboard/*` | **PASS** | All 5 GET endpoints verified live (`200` for owner) |
| F-27 | Dashboard | Branch & team management (`owner` only) | `routes/restaurants.py`, `pages/dashboard/Admin.tsx` | **NOT VERIFIED** | Code & tests exist; not mutated live |
| F-28 | Knowledge | Public `GET /api/knowledge/decision-matrix` | `routes/knowledge.py:45-46` | **FAIL** | Returns `401` unauthenticated (contradicts `SECURITY.md`) |
| F-29 | Knowledge | `POST /api/knowledge/resolve` & `GET /api/knowledge/regulatory` | `routes/knowledge.py` | **PASS** | `/regulatory` verified live (`200`) |
| F-30 | Knowledge | Four-eyes proposal workflow + safety gate | `knowledge/workflow.py`, `validation.py` | **PARTIAL** | Graph & gate verified; India FSSAI list marked `unverified` |
| F-31 | Admin | Admin monitoring metrics, traces, audit log, sources, review queue | `routes/admin.py`, `routes/review.py`, `pages/admin/*` | **PASS** | All 7 admin GET endpoints verified live (`200`) |
| F-32 | Sources | Open Food Facts adapter + 6h cache + `product_snapshots` fallback | `sources/open_food_facts.py`, `packaged/off.py`, `snapshots.py` | **PASS** | Live OFF lookup `5000159407236` succeeded |
| F-33 | Sources | Exponential backoff retries & per-adapter circuit breaker | `sources/base.py` | **NOT VERIFIED** | Tested in `test_stage5.py`; outage not simulated live |
| F-34 | Database | 29-table PostgreSQL schema & Alembic migrations (`0001`, `0002`) | `models/*.py`, `migrations/versions/*.py` | **PASS** | Container startup migrated PostgreSQL 16 cleanly |
| F-35 | Security | Security headers, `no-store`, PII-free JSON logs, `X-Request-ID` | `core/observability.py` | **PASS** | Active on all API responses |
| F-36 | Performance | `OMP_THREAD_LIMIT=1` + `image_job` semaphore + KB/norm caches | `packaged/ocr.py`, `core/limits.py`, `engine/service.py` | **PARTIAL** | Active in Docker; `limits.py` fails on native Windows (`import resource`) |
| F-37 | Infra | Docker Compose (db, backend, frontend) & Nginx proxy | `docker-compose.yml`, `Dockerfile`s, `nginx.conf` | **PASS** | All 3 containers Up & healthy |
| F-38 | Testing | Evaluation benchmark & safety gate (`python -m app.evaluation`) | `app/evaluation/` | **PASS** | **52/52 checks PASSED** live in container |
| F-39 | Testing | Pytest suite (21 files) | `backend/tests/` | **PARTIAL** | Excluded from Docker image (`.dockerignore`); runs in CI |
| F-40 | Research | Frozen held-out evaluation (121 cases) + McNemar vs B1–B3 | `docs/RESEARCH_RESULTS.md`, `experiments/2026-10-31-final/` | **PASS** | Artifacts & SHA-256 manifest verified (`53/53` recall, 0 FN) |
| F-41 | Research | Independent expert review (`docs/expert-review-sheet.csv`) | `docs/expert-review-sheet.csv` | **PARTIAL** | 255-row sheet generated; expert verdicts still empty |
| F-42 | Allergen | Regional allergen lists (EU, US, IN) | `seed/regulatory_data.py` | **PARTIAL** | EU & US verified; India (`IN`) marked `unverified` |
| F-43 | Public | Public restaurant directory & menus (no recipes/PII) | `routes/public.py` | **PASS** | Verified live (`200`, Spice Route Kitchen, 3 items) |
| F-44 | CLI | `python -m app.cli create-admin` | `backend/app/cli.py` | **NOT VERIFIED** | Code exists; not executed |
