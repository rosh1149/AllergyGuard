# AllergyGuard Zero-Budget Search & AI Feasibility Study (₹0 Budget)

**Date:** `2026-12-11`  
**Constraint:** **₹0 total budget** — zero paid API subscriptions, zero payment cards, zero purchased credits, zero paid cloud infrastructure.  
**Host Hardware Measured:** 12 CPU cores, 15.68 GiB RAM (`16,835,284,992` bytes), no discrete GPU/VRAM.

---

## 1. Candidate Technologies Evaluated

| Technology | Financial Cost | Card Required? | Rate Limits & Quotas | Indian Product & Manufacturer Coverage | Latency & Hardware | Privacy & Licensing | Verdict |
|---|---|---|---|---|---|---|---|
| **Brave Search API** (current) | Paid plan required for API access | **Yes** | Subscription-bound | Good | ~300–800 ms | Proprietary API | **REJECTED / REMOVED** (violates ₹0 / no-card rule) |
| **SearXNG (Self-Hosted Docker)** | **₹0** | **No** | Self-controlled + upstream engine limits | Good (aggregates DuckDuckGo, Wikipedia, Qwant, Bing, etc. without Brave) | ~400–1500 ms local; ~150–300 MB RAM | AGPL-3.0; all queries stay local between backend and SearXNG | **SELECTED** for local Docker web discovery |
| **Open Food Facts API** | **₹0** | **No** | Polite User-Agent + rate limits (6h cached locally) | Moderate–Good for packaged barcodes/names | ~400–1500 ms (cached `0 ms`) | ODbL-1.0 (open database, attribution preserved) | **RETAINED** as primary product DB |
| **Approved Manufacturer Web Retrieval** | **₹0** | **No** | Self-throttled + SSRF-hardened | High for approved Indian & global brands | ~300–1200 ms | Untrusted HTML parsed deterministically | **RETAINED & HARDENED** (SSRF + redirect validation) |
| **OpenRouter Free (`openrouter/free` / `:free`)** | **₹0** | **No** | **20 RPM, 50 RPD** for $0 accounts (failed calls count toward RPD) | N/A (NLP/Vision reasoning) | ~1.5–6 s; 0 local RAM | Some free providers may log prompts -> never send user PII | **SELECTED (STRICT FREE-ONLY)** with 50 RPD budget & deterministic fallback |
| **Local SmolVLM2 (`local-vision` Docker profile)** | **₹0** | **No** | Unlimited locally | N/A | ~1.5–2 GB model; slow on CPU-only (no GPU on host) | Apache-2.0 / local-only | **OPTIONAL ONLY** (`profiles: ["local-vision"]`, never mandatory) |
| **Wikipedia / Wikidata** | **₹0** | **No** | Polite User-Agent | Good for general ingredient synonyms, poor for SKU-level labels | ~200–600 ms | CC BY-SA / CC0 | **SUPPORTING ONLY** (via SearXNG or knowledge curation, never SKU label authority) |

---

## 2. Cloud Deployment Reality Check (`render.yaml` & `frontend/vercel.json`)
- **Render Free Tier (`render.yaml`):** Runs a single Docker web service (`allergyguard-api`) + managed `allergyguard-db`. It **cannot** run an extra sidecar container (SearXNG) on the free tier without paying for an additional web/private service.
- **Architectural Consequence:**
  - **Local / Docker Compose (`docker-compose.yml`):** Includes `searxng` (`profiles: ["searxng"]` or default local stack) so developers and local deployments get full zero-budget web search (`WEB_SEARCH_PROVIDER=searxng`, `SEARXNG_BASE_URL=http://searxng:8080`).
  - **Free Cloud (`render.yaml`):** Sets `WEB_SEARCH_ENABLED=false` / `WEB_SEARCH_PROVIDER=disabled` so cloud deployments run cleanly with Open Food Facts + approved manufacturer URLs + OpenRouter free + deterministic engine at ₹0.

---

## 3. Selected Zero-Budget Architecture
1. **Primary Evidence:** Uploaded package label photos (Tesseract OCR) + verified product/restaurant DB records.
2. **Product Database:** Open Food Facts (`world.openfoodfacts.org`) with `TTLCache` + circuit breaker.
3. **Manufacturer & Web Discovery:** Admin-approved `ManufacturerPageAdapter` + self-hosted **SearXNG** (`SearxngSearch` JSON API, Brave upstream disabled) with strict SSRF protection, private-IP blocking, size caps, and `identity_check()`.
4. **AI Assistance (Strictly Free-Only):** `OpenRouterService` locked to `openrouter/free` or `:free` models (explicitly rejecting paid models and paid plugins), enforcing a configurable daily budget (`OPENROUTER_DAILY_LIMIT=45` to stay safely within OpenRouter's 50 RPD free allowance) and immediate deterministic `template_explanation()` fallback.
5. **Safety Invariant:** Neither SearXNG snippets nor OpenRouter responses can ever override the deterministic 4-outcome engine (`PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, `NOT_LISTED_IN_VERIFIED_RECORDS`) or certify food safety.
