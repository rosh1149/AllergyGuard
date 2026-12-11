# 13 — External Services and Deployment

## 1. External Integrations

| Service | Module | Config Keys | Auth Required? | Fallback Behavior |
|---|---|---|---|---|
| **Open Food Facts** | `packaged/off.py`, `sources/open_food_facts.py` | `OFF_BASE_URL` (`https://world.openfoodfacts.org`), `OFF_TIMEOUT_SECONDS=8` | No (User-Agent only) | `TTLCache` (6h hit, 10m miss, 1h search), retries (2x), circuit breaker (5 fails -> 60s open), local `ProductSnapshot` fallback, else `UNKNOWN`. |
| **OpenRouter API** | `core/llm.py` | `LLM_PROVIDER=openrouter`, `OPENROUTER_ENABLED=true`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL=openrouter/free`, `OPENROUTER_VISION_MODEL`, per-task timeouts (`4s`/`6s`/`12s`), `OPENROUTER_BREAKER_THRESHOLD=3` | **Yes** (`OPENROUTER_API_KEY`) | Pooled `httpx.Client`, `<untrusted_data>` prompt-injection sanitization, circuit breaker (3 fails -> 60s open), immediate deterministic fallback (`template_explanation`, `staff_questions`, normalizer). |
| **Local HTTP VLM** | `packaged/vision.py` (`LocalHttpVisionProvider`) | `VISION_PROVIDER=local_http`, `LOCAL_VISION_SERVICE_URL`, `LOCAL_VISION_MODEL=HuggingFaceTB/SmolVLM2-2.2B-Instruct` | Optional external server (`docker-compose.yml` `profiles: ["local-vision"]`) | `health_check()` probes `/health` & `/v1/models`; returns `None` if unavailable; packaged pipeline proceeds with barcode/OCR/name search. |
| **SearXNG Web Search** | `sources/web.py` (`SearxngSearch`, `WebSearchAdapter`) | `WEB_SEARCH_ENABLED=true`, `WEB_SEARCH_PROVIDER=searxng`, `SEARXNG_BASE_URL=http://localhost:8888`, `WEB_SEARCH_TIMEOUT=8` | **No** (self-hosted Docker `profiles: ["searxng"]`, ₹0) | Disabled when `SEARXNG_BASE_URL` is empty (e.g. Render free tier); `WebSearchAdapter` returns `skipped`. SSRF guard blocks private IPs & unsafe redirects. |
| **Manufacturer Pages** | `sources/web.py` (`ManufacturerPageAdapter`) | `MANUFACTURER_PAGES_ENABLED=true`, DB `manufacturer_sites` | Admin domain approval | Only admin-approved domains count as `manufacturer`; others are `web_page` (`UNKNOWN`). |
| **Openverse & Wikimedia Commons** | `images/providers.py`, `images/discovery.py` | `IMAGE_DISCOVERY_ENABLED=true`, `IMAGE_PROVIDER_PRIORITY=openverse,wikimedia` | No | Validates CC/public-domain licenses + relevance `>=45.0`; falls back to internal SVG botanical sticker. |
| **Tesseract OCR** | `packaged/ocr.py` | `TESSERACT_CMD` (or `tesseract` on PATH) | Local binary | `OcrResult("", 0.0, available=False)`; pipeline notes OCR unavailable. |

## 2. Deployment & CI/CD Configuration
- **Docker Compose (`docker-compose.yml` & `docker-compose.test.yml`):** `db` (`postgres:16-alpine`), `backend` (`./backend/Dockerfile`, Uvicorn on `8000`), `frontend` (`./frontend/Dockerfile` + `nginx.conf` on `8080`), optional `local-vision` (`profiles: ["local-vision"]`), and optional `redis` (`redis:7-alpine`, `profiles: ["redis"]`). Isolated testing uses `docker-compose.test.yml` (`test-db` on port `5434` + `test-runner` with Tesseract 5.5.0).
- **Render (`render.yaml`):** Free-tier `allergyguard-api` Docker web service + `allergyguard-db` PostgreSQL 16; `SEED_DEMO_DATA=false`, `ENVIRONMENT=production`, `JWT_SECRET` auto-generated, `healthCheckPath: /api/health`.
- **Vercel (`frontend/vercel.json`):** SPA rewrite `(.*) -> /index.html`. Requires `VITE_API_BASE_URL` pointing to Render API.
- **GitHub Actions (`.github/workflows/ci.yml`):**
  1. `safety-gate`: `python -m app.evaluation --report evaluation-report.md --json evaluation.json` (52 checks).
  2. `backend-tests`: PostgreSQL 16 service + `tesseract-ocr` + `fonts-lohit-deva` + `python -m pytest -q`.
  3. `frontend`: Node 22 + `npm ci` + `npm run build` (`tsc -b && vite build`).
  4. `release`: Runs on push to `main` when all 3 jobs pass.
