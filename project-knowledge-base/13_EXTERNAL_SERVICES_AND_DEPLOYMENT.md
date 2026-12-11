# 13 — External Services and Deployment

## 1. External Integrations

| Service | Module | Config Keys | Auth Required? | Fallback Behavior |
|---|---|---|---|---|
| **Open Food Facts** | `packaged/off.py`, `sources/open_food_facts.py` | `OFF_BASE_URL` (`https://world.openfoodfacts.org`), `OFF_TIMEOUT_SECONDS=8` | No (User-Agent only) | `TTLCache` (6h hit, 10m miss, 1h search), retries (2x), circuit breaker (5 fails -> 60s open), local `ProductSnapshot` fallback, else `UNKNOWN`. |
| **OpenRouter API** | `core/llm.py` | `LLM_PROVIDER=openrouter`, `OPENROUTER_ENABLED=true`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL=openrouter/free`, `OPENROUTER_VISION_MODEL` | **Yes** (`OPENROUTER_API_KEY`) | Immediate deterministic fallback (`template_explanation`, `staff_questions`, normalizer) on missing key, `401/403/404/429`, or timeout. |
| **Local HTTP VLM** | `packaged/vision.py` (`LocalHttpVisionProvider`) | `VISION_PROVIDER=local_http`, `LOCAL_VISION_SERVICE_URL`, `LOCAL_VISION_MODEL=HuggingFaceTB/SmolVLM2-2.2B-Instruct` | Optional external server | Returns `None`; packaged pipeline proceeds with barcode/OCR/name search. |
| **Brave Web Search** | `sources/web.py` (`BraveSearch`) | `WEB_SEARCH_PROVIDER=brave`, `WEB_SEARCH_API_KEY` | **Yes** (`WEB_SEARCH_API_KEY`) | Disabled when unset; `WebSearchAdapter` returns `skipped`. |
| **Manufacturer Pages** | `sources/web.py` (`ManufacturerPageAdapter`) | `MANUFACTURER_PAGES_ENABLED=true`, DB `manufacturer_sites` | Admin domain approval | Only admin-approved domains count as `manufacturer`; others are `web_page` (`UNKNOWN`). |
| **Openverse & Wikimedia Commons** | `images/providers.py`, `images/discovery.py` | `IMAGE_DISCOVERY_ENABLED=true`, `IMAGE_PROVIDER_PRIORITY=openverse,wikimedia` | No | Validates CC/public-domain licenses + relevance `>=45.0`; falls back to internal SVG botanical sticker. |
| **Tesseract OCR** | `packaged/ocr.py` | `TESSERACT_CMD` (or `tesseract` on PATH) | Local binary | `OcrResult("", 0.0, available=False)`; pipeline notes OCR unavailable. |

## 2. Deployment & CI/CD Configuration
- **Docker Compose (`docker-compose.yml`):** `db` (`postgres:16-alpine`), `backend` (`./backend/Dockerfile`, Uvicorn on `8000`), `frontend` (`./frontend/Dockerfile` + `nginx.conf` on `8080`).
- **Render (`render.yaml`):** Free-tier `allergyguard-api` Docker web service + `allergyguard-db` PostgreSQL 16; `SEED_DEMO_DATA=false`, `ENVIRONMENT=production`, `JWT_SECRET` auto-generated, `healthCheckPath: /api/health`.
- **Vercel (`frontend/vercel.json`):** SPA rewrite `(.*) -> /index.html`. Requires `VITE_API_BASE_URL` pointing to Render API.
- **GitHub Actions (`.github/workflows/ci.yml`):**
  1. `safety-gate`: `python -m app.evaluation --report evaluation-report.md --json evaluation.json` (52 checks).
  2. `backend-tests`: PostgreSQL 16 service + `tesseract-ocr` + `fonts-lohit-deva` + `python -m pytest -q`.
  3. `frontend`: Node 22 + `npm ci` + `npm run build` (`tsc -b && vite build`).
  4. `release`: Runs on push to `main` when all 3 jobs pass.
