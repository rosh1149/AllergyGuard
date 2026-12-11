# AllergyGuard Zero-Budget Implementation Report

**Date:** `2026-12-11`  
**Budget:** **₹0** (zero paid APIs, zero payment cards, zero paid infrastructure)  
**Selected Architecture:** Self-hosted SearXNG (`docker.io/searxng/searxng@sha256:649ac027b32c7175cd21f7dfb52d2aac208a4366d8fdb5df9861320b8c377581`) + Open Food Facts + SSRF-hardened Approved Manufacturer Retrieval + Strict Free-Only OpenRouter (`openrouter/free`, 45 RPD cap) + Deterministic-First Safety Engine.

---

## 1. Brave Search Removal
- Removed `BraveSearch` class and `X-Subscription-Token` API calls from `backend/app/sources/web.py`.
- Removed `web_search_api_key` from `backend/app/core/config.py`, `.env.example`, `render.yaml`, and `backend/tests/test_openrouter_llm.py`.
- Historical `assessments` rows in PostgreSQL are untouched and preserved.

---

## 2. SearXNG & SSRF-Hardened Retrieval (`backend/app/sources/web.py`, `searxng/settings.yml`, `docker-compose.yml`)
- **SearXNG Deployment:** Configured `searxng/settings.yml` with `formats: [html, json]`, `brave` upstream disabled, `limiter: false`, and free engines enabled (`duckduckgo`, `startpage`, `wikipedia`, `wikidata`). Added `searxng` service to `docker-compose.yml` under `profiles: ["searxng"]`, bound to `127.0.0.1:8888:8080`.
- **Backend Adapter (`SearxngSearch` & `WebSearchAdapter`):**
  - Queries `GET /search?q=...&format=json`, deduplicates URLs, caches hits in `TTLCache` (`web_search_cache_ttl_seconds=3600`), and prioritizes admin-approved manufacturer domains first.
  - Distinguishes empty results (`[]`) from `rate_limited` (`429`), `unavailable` (timeouts / `>= 400`), and `malformed` JSON.
  - Never transmits user allergy profiles, emails, or PII in search queries.
- **SSRF Guard (`validate_public_http_url` & `fetch_page`):**
  - Rejects non-`http(s)` schemes, `localhost`, `.local`, `.internal`, and private/loopback/link-local/reserved IP addresses (both literal IPs and DNS-resolved IPs).
  - Disables automatic redirects (`follow_redirects=False`) and validates every redirect `Location` target (up to 3 hops) before fetching.

---

## 3. Strict Free-Only OpenRouter Enforcement (`backend/app/core/llm.py`, `config.py`)
- `OpenRouterService.is_free_model()` allows only `"openrouter/free"` or `":free"` models (rejecting paid models and `:online` plugins when `openrouter_free_only=True`).
- Enforces `openrouter_daily_limit=45` (UTC daily counter, Redis-backed when `REDIS_URL` is configured) to stay within OpenRouter's free 50 RPD / 20 RPM limits, with immediate deterministic `template_explanation()` fallback.

---

## 4. Modified & Added Files
- `ZERO_BUDGET_FEASIBILITY_STUDY.md`, `ZERO_BUDGET_IMPLEMENTATION_REPORT.md`, `ZERO_BUDGET_CONFIGURATION.md`, `ZERO_BUDGET_TEST_RESULTS.md`
- `searxng/settings.yml`, `docker-compose.yml`, `.env.example`, `render.yaml`
- `backend/app/core/config.py`, `backend/app/core/llm.py`, `backend/app/sources/web.py`
- `backend/tests/test_openrouter_llm.py`, `backend/tests/test_zero_budget_searxng.py`
- `MANUAL_ACTIONS_REQUIRED.md`, `project-knowledge-base/13_EXTERNAL_SERVICES_AND_DEPLOYMENT.md`
