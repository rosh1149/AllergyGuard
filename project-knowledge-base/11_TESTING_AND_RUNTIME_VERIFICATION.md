# 11 — Testing and Runtime Verification

## 1. Checks Executed (`2026-12-11`, Commit `60e820e` + Phases 1–4 Implementation)

| Check | Command | Environment | Exit | Result |
|---|---|---|---|---|
| **Frontend Typecheck & Build** | `cd frontend; npm run typecheck; npm run build` | Windows, Node/Vite `7.3.7`, TS `5.9.3` | `0` | **PASSED**: `tsc -b` 0 errors; `vite build` 85 modules in `1.89s`. |
| **52-Check Safety Release Gate** | `cd backend; python -m app.evaluation` | Windows, Python `3.12.10`, `sentence-transformers` loaded | `0` | **PASSED**: `Release gate PASSED: 52/52 checks passed.` |
| **Full Backend Suite (Isolated Docker Postgres + Tesseract)** | `docker compose -f docker-compose.test.yml down; docker compose -f docker-compose.test.yml run --rm test-runner python -m pytest -q` | Linux container, Python `3.12`, Tesseract `5.5.0`, Postgres 16 (`test-db`) | `0` | **PASSED**: `541 passed, 3 warnings in 193.87s` (clean full-suite pass across all DB, migration, security, OCR, packaged, restaurant, knowledge, Indian platform, community, and Phase 1–4 tests). |
| **Dev-Only Baselines & Ablations** | `cd backend; python -m app.evaluation.experiments --dev-only` | Windows, Python `3.12.10` | `0` | **PASSED**: `proposed` F1 `1.000`, `0` FN vs `b1_exact` `0.533`, `b2_synonyms` `0.879`, `b3_knowledge` `0.898`. |
| **Phase 3 & 4 + Security + Packaged + Migrations** | `docker compose -f docker-compose.test.yml run --rm test-runner python -m pytest tests/test_phase4_production.py tests/test_phase3_restaurant_and_eval.py tests/test_packaged.py tests/test_security.py tests/test_migrations.py -q` | Linux container (`test-runner` + `test-db`) | `0` | **PASSED**: `46 passed, 3 warnings in 49.35s`. |
| **Synthetic OCR Eval (Tesseract 5.5.0)** | `docker compose -f docker-compose.test.yml run --rm --no-deps test-runner sh -c "python -m app.evaluation.ocr_eval --generate /tmp/ocr-synth && python -m app.evaluation.ocr_eval --validate /tmp/ocr-synth && python -m app.evaluation.ocr_eval /tmp/ocr-synth"` | Linux container (`test-runner`) | `0` | **PASSED**: 25 synthetic labels: CER `0.000`, WER `0.000`, allergen recall `1.000`, FN `0`, FP `0`, mean latency `330.8 ms` (`P95 489.5 ms`). |
| **Live Open Food Facts Lookup** | `OpenFoodFactsClient().get_product('5000159407236')` | Windows, live HTTPS to `world.openfoodfacts.org` | `0` | **PASSED**: Returned `Mars Mars 51 g` (`ingredients_len=299`). |
| **Live Docker Stack Health** | `GET http://localhost:8000/api/health`, `GET http://localhost:8080/` | Running Docker Compose containers | `0` | **PASSED**: Backend `200 OK`, Frontend `200 OK`. |

## 2. Remaining External / Human Verification Blockers
1. **Live OpenRouter & Brave Search Keys:** `OPENROUTER_API_KEY` and `WEB_SEARCH_API_KEY` are unset in local `.env`; live remote LLM/search calls were not executed (mocked tests pass).
2. **Playwright Browser E2E (`frontend/e2e/`):** `playwright` npm package is not installed on the Windows host.
3. **Real-World OCR Dataset (>= 50 real photos), Expert Review (255 rows), and Human Usability Study:** Pending human collection/participation (see `MANUAL_RESEARCH_TASKS.md`).
