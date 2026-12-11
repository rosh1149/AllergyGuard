# AllergyGuard Final Test Results (`2026-12-11`)

## 1. Executed Suites After Final Code Changes

| Suite | Command | Environment | Exit | Result |
|---|---|---|---|---|
| **Complete Backend Suite (All Tests)** | `docker compose -f docker-compose.test.yml run --rm test-runner python -m pytest -q` | Linux container (`test-runner`), Tesseract `5.5.0`, Postgres 16 (`test-db`) | `0` | **PASSED (`556 passed, 3 warnings in 173.37s`)** |
| **AI Policy, Zero-Budget & Phase 1–4 Regression Suite** | `docker compose -f docker-compose.test.yml run --rm test-runner python -m pytest tests/test_ai_escalation_policy.py tests/test_zero_budget_searxng.py tests/test_phase4_production.py tests/test_phase3_restaurant_and_eval.py tests/test_phase2_ai_perf.py tests/test_phase1_accuracy_safety.py tests/test_openrouter_llm.py -q` | Linux container (`test-runner`), Tesseract `5.5.0`, Postgres 16 (`test-db`) | `0` | **PASSED (`48 passed, 3 warnings in 12.57s`)** |
| **52-Check Safety Release Gate** | `cd backend; python -m app.evaluation` | Windows, Python `3.12.10` | `0` | **PASSED (`Release gate PASSED: 52/52 checks passed.`)** |
| **Frontend Typecheck & Production Build** | `cd frontend; npm run typecheck; npm run build` | Windows, TS `5.9.3`, Vite `7.3.7` | `0` | **PASSED (`tsc -b` 0 errors; `vite build` 85 modules in `2.56s`)** |
| **Live HTTP Packaged-Food Benchmark** | `python scratch/live_verify.py` -> `http://localhost:8000/api/analyze/packaged` | Live Docker Compose (`db` + `redis` + `searxng` + `backend` + Tesseract `5.5.0`) | `0` | **PASSED**: Cold `3.04s`, Warm `0.90s–1.20s`, Mixed-3-product rejection `1.61s` (excluded from history) |
| **Playwright Chrome Browser E2E** | `cd frontend; node e2e/phase_final_e2e.cjs` | Chrome headless against `http://localhost:8080` | `1`* | **Steps 1–7 passed** (login, text, packaged single, mixed rejection, restaurant, `390x844` mobile overflow=`false`, logout); *1 static `404` console resource (e.g. `favicon.ico`) |
| **Live Redis Integration** | `docker exec -e REDIS_URL=redis://redis:6379/0 allergyguard-backend-1 python -c "..."` | Live `redis:7-alpine` | `0` | **PASSED**: `429 Retry-After: 60`, `900s` login lockout, cache & Pub/Sub `True` |
| **Live SearXNG Indian Product Benchmark** | `SearxngSearch('http://localhost:8888')` | Live `searxng` Docker container | `0` | **PASSED**: `8` results/query; `Britannia`/`Haldiram`/`MTR` official manufacturer domains ranked first; social/recipes filtered |
| **Real-World Provisional OCR Eval (`data/ocr-real/`)** | `docker compose -f docker-compose.test.yml run --rm test-runner python -m app.evaluation.ocr_eval /data/ocr-real` | Linux container (`test-runner`), Tesseract `5.5.0` | `0` | **PASSED (`8` real OFF photos, provisional)**: mean CER `3.603`, WER `4.467`, allergen precision `0.500`, recall `0.222`, `0` FP, mean latency `525.0 ms` |
