# 03 — System Architecture

## 1. Verified Component Architecture
AllergyGuard is structured as a modular monolith: one **FastAPI** backend service (`backend/app/main.py`), one **PostgreSQL 16** database (`backend/app/db/`), and one **React 19 + TypeScript** single-page application (`frontend/src/App.tsx`).

```mermaid
flowchart TB
  subgraph Client["React 19 + TypeScript SPA (frontend/src/)"]
    AUTH_UI["Auth Pages (/login, /signup)"]
    CUST_UI["Customer Pages (Checks, History, Indian Explorer, Passport, Community)"]
    REST_UI["Restaurant Dashboard (/dashboard/*)"]
    REV_UI["Reviewer Dashboard (/reviewer)"]
    ADMIN_UI["Admin Console (/admin/*)"]
    SYNC["SyncProvider (REST + WebSocket /api/ws)"]
  end

  subgraph API["FastAPI Service (backend/app/main.py)"]
    MW["RequestContextMiddleware + CORS"]
    DEPS["Auth & RBAC (deps.py, security.py, RestaurantAccess)"]
    ROUTES["19 Route Modules (141 HTTP + 1 WS)"]
  end

  subgraph Pipelines["Domain Pipelines & Services"]
    PKG["Packaged Pipeline (orchestrator.py, identity.py, barcode.py, ocr.py, vision.py)"]
    RST["Restaurant Pipeline (pipeline.py, recipes.py, fallback.py, feedback.py, vision.py)"]
    IND["Indian Platform & PDF (indian_platform.py, passport_pdf.py)"]
    COMM["Community & Realtime (community/service.py, realtime/manager.py)"]
    IMG["Ingredient Image Discovery (discovery.py, providers.py, stickers.py)"]
    SRC["Source Adapters + Circuit Breaker (sources/base.py, open_food_facts.py, web.py, label.py, restaurant.py)"]
  end

  subgraph Engine["Shared Deterministic Allergen Engine (backend/app/engine/)"]
    NORM["Multi-Stage Normalizer + RapidFuzz + SemanticIndex"]
    NER["Hybrid Ingredient NER (ner.py)"]
    KB["KnowledgeBase Graph & FoodOn Traversal (knowledge.py)"]
    ASSESS["Evidence Fusion, Freshness, Conflicts & Rules R1-R6 (assess.py, rules.py)"]
    EXP["Guarded Explanation (explain.py)"]
  end

  subgraph Infra["Data, Background & External Services"]
    DB[("PostgreSQL 16\n48 Tables · 8 Alembic Migrations")]
    BG["Background ThreadPoolExecutor (background.py)"]
    OFF["Open Food Facts API"]
    OR["OpenRouter API (optional)"]
    LVIS["Local HTTP VLM (optional)"]
    BRAVE["Brave Search API (optional)"]
    IMG_EXT["Openverse & Wikimedia Commons (optional)"]
  end

  Client -->|HTTP/WS /api| MW --> DEPS --> ROUTES
  ROUTES --> PKG & RST & IND & COMM & IMG
  PKG --> SRC
  RST --> SRC
  PKG & RST --> Engine
  ROUTES -->|"POST /analyze/text"| Engine
  NORM --> NER --> KB --> ASSESS --> EXP
  EXP -.optional.-> OR
  PKG -.optional.-> OR & LVIS
  RST -.optional.-> OR
  SRC -.optional.-> OFF & BRAVE
  IMG -.optional.-> IMG_EXT
  ROUTES & COMM & PKG & RST & Engine --> DB
  Engine & IMG --> BG --> DB
```

## 2. GitDiagram Reference Reconciliation
The GitDiagram snapshot (`https://gitdiagram.com/rosh1149/allergyguard`) captures the core original architecture accurately in spirit, but **omits significant modules added later** and contains **outdated provider assumptions**:

| GitDiagram Node / Path | Verified Current Status | Discrepancy / Omission |
|---|---|---|
| `frontend/src/App.tsx`, `api/client.ts`, `auth/AuthContext.tsx`, `i18n/I18nContext.tsx` | Verified present | Omits `api/sync.tsx` (WebSocket real-time sync), `pages/indian/*`, `pages/community/*`, `pages/reviewer/ReviewerDashboard.tsx`, `pages/admin/KnowledgePage.tsx`, `components/NotificationBell.tsx`, `components/IngredientImage.tsx`. |
| `backend/app/main.py`, `api/routes/`, `core/config.py` | Verified present (19 route modules) | GitDiagram does not enumerate the newer routes (`indian_platform.py`, `community.py`, `community_sharing.py`, `reviewer.py`, `ingredient_images.py`). |
| `backend/app/engine/service.py`, `knowledge.py`, `core/llm.py`, `core/similarity.py` | Verified present | Omits `engine/normalize.py`, `engine/ner.py`, `engine/semantic.py`, `engine/assess.py`, `engine/rules.py`, `engine/explain.py`, `engine/decision_matrix.py`, `engine/ablation.py`. Also `core/llm.py` now implements `OpenRouterService` (not Anthropic Claude or Google Gemini). |
| `backend/app/packaged/pipeline.py`, `identity.py`, `images.py`, `ocr.py`, `off.py` | Verified present | Omits `packaged/orchestrator.py` (parallel async stage coordinator), `packaged/barcode.py`, `packaged/snapshots.py`, `packaged/vision.py`. |
| `backend/app/restaurant/pipeline.py`, `sources/restaurant.py` | Verified present | Omits `restaurant/recipes.py`, `restaurant/feedback.py`, `restaurant/fallback.py`, `restaurant/vision.py`. |
| `backend/app/db/session.py`, `models/common.py`, `review/queue.py`, `core/background.py`, `community/service.py`, `services/indian_platform.py` | Verified present | Omits `realtime/manager.py`, `images/` (4 modules), `knowledge/workflow.py`, `knowledge/validation.py`, `services/passport_pdf.py`, `services/admin_audit.py`, `evaluation/` (18 files). |

## 3. Module Dependency & Layering Rules
1. **Routes -> Services/Pipelines -> Engine -> Models:** Routes in `backend/app/api/routes/` handle HTTP parsing, RBAC (`CurrentCustomer`, `CurrentReviewer`, `CurrentAdmin`, `RestaurantAccess`), and commit/return responses.
2. **Thread-Safety & Session Isolation:** In `packaged/orchestrator.py`, concurrent barcode/OCR/vision tasks run in a bounded `ThreadPoolExecutor` (`_get_executor()`) without touching the request's SQLAlchemy `Session`; database reads/writes stay on the owning request thread (`_finalize_packaged_analysis`).
3. **Background Execution (`core/background.py`):** Deferred tasks (e.g., `record_unresolved`, ingredient image discovery) are submitted to a `ThreadPoolExecutor` (`background_workers=2`) that opens its own `SessionLocal()` per job, or runs inline when `BACKGROUND_INLINE=true` (tests).
4. **Source Adapter Resilience (`sources/base.py`):** External HTTP sources (`OpenFoodFactsAdapter`, `ManufacturerPageAdapter`, `WebSearchAdapter`) extend `SourceAdapter` with exponential backoff (`source_max_attempts=2`, `source_backoff_seconds=0.3`) and per-adapter circuit breakers (5 consecutive failures open circuit for 60s).

## 4. Deployment Architecture
- **Local / Docker (`docker-compose.yml`):** 3 containers (`db`: `postgres:16-alpine`, `backend`: FastAPI/Uvicorn on port `8000`, `frontend`: Nginx serving Vite build + proxying `/api` on port `8080`).
- **Cloud Split (`render.yaml` + `frontend/vercel.json`):**
  - Backend: Render Docker web service (`allergyguard-api`) + managed PostgreSQL 16 (`allergyguard-db`), health check `/api/health`.
  - Frontend: Vercel static SPA (`npm run build`), rewrites all non-asset routes to `/index.html`, connects to backend via `VITE_API_BASE_URL`.
- **Single-Process State Caveat:** Login throttling (`core/throttle.py`), photo-job semaphores (`core/limits.py`), TTLCaches (`core/cache.py`), circuit breakers (`sources/base.py`), and WebSocket rooms (`realtime/manager.py`) are stored in-process memory. Multi-worker scaling would require Redis/external pub-sub.
