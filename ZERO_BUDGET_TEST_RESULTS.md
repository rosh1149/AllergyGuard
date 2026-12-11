# AllergyGuard Zero-Budget Test & Live Verification Results

**Date:** `2026-12-11`  
**SearXNG Image Verified:** `docker.io/searxng/searxng@sha256:649ac027b32c7175cd21f7dfb52d2aac208a4366d8fdb5df9861320b8c377581`

## 1. Live SearXNG Search Results (`http://localhost:8888/search?format=json`)
| Query | Cold/Warm | Latency | Results | Top URL Observed |
|---|---|---|---|---|
| `Parle-G Original biscuits ingredients` | Cold | `2704.4 ms` | `8` | `https://metricpoint.ai/blog/parle-g-biscuits-ingredients` |
| `Amul pasteurised butter ingredients` | Warm | `604.6 ms` | `8` | `https://www.myhealthybreakfast.in/products/amul-butter-pasteurised` |
| `MTR Masala Dosa mix ingredients` | Warm | `622.7 ms` | `8` | `https://hebbarskitchen.com/instant-dosa-mix-recipe/` |

## 2. Live Open Food Facts Lookup
- `OpenFoodFactsClient().get_product('5000159407236')` -> `Mars Mars 51 g` (`ingredients_len=299`).

## 3. Automated Test Suites
- **Zero-budget, OpenRouter, Phase 1/2 unit suites (`cd backend; python -m pytest tests/test_zero_budget_searxng.py tests/test_openrouter_llm.py tests/test_phase2_ai_perf.py tests/test_phase1_accuracy_safety.py tests/test_ai_ml_enhancements.py tests/test_packaged_parallel_pipeline.py --noconftest -q`):** **PASSED (`44 passed, 1 warning in 49.30s`)**.
- **Stage 3, SearXNG & Phase 4 DB integration suites (`docker compose -f docker-compose.test.yml run --rm test-runner python -m pytest tests/test_stage3.py tests/test_zero_budget_searxng.py tests/test_phase4_production.py -q`):** **PASSED (`22 passed, 1 warning in 21.67s`)**.
- **52-Check Safety Release Gate (`cd backend; python -m app.evaluation`):** **PASSED (`52/52 checks passed`)**.
- **Frontend Typecheck & Production Build (`cd frontend; npm run typecheck; npm run build`):** **PASSED** (`tsc -b` + `vite build`).
