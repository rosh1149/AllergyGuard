# 01 — Project Master Context

## 1. Project Identity
- **Name:** AllergyGuard
- **Domain:** Food-allergy decision-support system for packaged foods and restaurant dishes, with specialized Indian ingredient/dish knowledge and multilingual support (English, Marathi, Hindi).
- **Repository:** `https://github.com/rosh1149/allergyguard`
- **Audited Snapshot:** Branch `main`, commit `60e820e4cbdf8766949e4bb5c0f17563cd543785` (`2026-12-03`), audited `2026-12-11`.
- **Core Philosophy:** **Asymmetric, conservative food-allergy reporting.** Missing, stale, incomplete, conflicting, or unverified evidence **never** yields a "safe" or `NOT_LISTED_IN_VERIFIED_RECORDS` conclusion. The system explicitly states what was found, what remains uncertain, and never guarantees food is safe to eat.

## 2. Problem Statement & Objectives
People with food allergies face hidden allergens (e.g., *sodium caseinate* for milk, *besan* vs. gluten, regional Indian ingredients like *hing* compounded with wheat flour), OCR errors on small-print labels, unverified restaurant menus, and ambiguous ingredient declarations (*vegetable oil*, *natural flavourings*, *lecithin*).

AllergyGuard addresses this by:
1. Capturing a customer's allergy profile once at sign-up (15 regulated allergens + custom terms) and applying it automatically to all checks.
2. Providing three customer analysis pathways: **Packaged Food** (photos/barcode/name), **Restaurant Dish** (registered branch recipes or unregistered public-recipe fallback), and **Manual Ingredient Text**.
3. Routing all evidence through a **single deterministic allergen engine** backed by an ontology/concept graph (209 concepts, 173 relations, 93 FoodOn mappings) and strict source-reliability policies.
4. Providing role-separated workflows for **Customers**, **Restaurant Teams** (`owner`, `manager`, `staff`), **Knowledge Reviewers** (`reviewer`), and **Knowledge Administrators** (`admin`).
5. Extending domain coverage for **Indian cuisine and regional languages** (`en`, `mr`, `hi`), including an Indian ingredient/dish explorer, hidden-ingredient detector, and Unicode PDF Allergy Passport.

## 3. Technology Stack
- **Backend:** Python 3.12+, FastAPI `0.162.0`, Uvicorn `0.54.0`, SQLAlchemy `2.1.6`, Alembic `1.20.1`, Pydantic `2.13.5`, `psycopg[binary] 3.3.6`.
- **Database:** PostgreSQL 16 (48 SQLAlchemy models across 8 Alembic migrations `0001`–`0008`).
- **Frontend:** React `19.3.1`, TypeScript `5.9.3`, React Router `7.18.5`, Vite `7.3.7`.
- **OCR & Barcode:** `pytesseract 0.3.13` (Tesseract OCR binary), `zxing-cpp 3.1.1`, `pillow 12.3.0`.
- **NLP / Matching:** `rapidfuzz 3.14.6`, custom regex/lexicon NER (`backend/app/engine/ner.py`), optional `sentence-transformers` (`all-MiniLM-L6-v2`) with built-in NumPy TF-IDF character/word n-gram fallback (`backend/app/engine/semantic.py`).
- **Optional External AI / Vision:** OpenRouter API (`https://openrouter.ai/api/v1/chat/completions`, default `openrouter/free`) via `httpx 0.28.1`; optional `local_http` vision server (e.g., SmolVLM2-2.2B-Instruct).
- **PDF & Images:** `fpdf2 2.9.0` (server-side Unicode PDF), Openverse & Wikimedia Commons ingredient image discovery with local SVG botanical sticker fallbacks.
- **Deployment & CI:** Docker Compose (`db`, `backend`, `frontend` Nginx), `render.yaml` (Render API + Postgres), `frontend/vercel.json` (Vercel SPA), GitHub Actions (`.github/workflows/ci.yml`).

## 4. Verified High-Level Architecture
- **Frontend (`frontend/src/`)**: Single-page React app with `RequireRole` route guards (`customer`, `restaurant`, `reviewer`, `admin`), REST client (`api/client.ts`), WebSocket `SyncProvider` (`api/sync.tsx`), and 3-locale i18n (`en`, `mr`, `hi`).
- **API Layer (`backend/app/api/routes/`)**: 142 endpoints (141 HTTP + 1 WebSocket `/api/ws`) behind JWT HS256 auth (`app/core/security.py`), `RestaurantAccess` tenant isolation (`app/api/deps.py`), and `RequestContextMiddleware` (`app/core/observability.py`).
- **Pipelines**:
  - **Packaged Pipeline (`app/packaged/`)**: Parallel-first async orchestrator (`orchestrator.py`) running image deduplication, `zxingcpp` barcode decoding, multi-image Tesseract OCR, progressive Open Food Facts lookup, conditional Vision escalation (`vision.py`), authoritative `IdentityResolver` (`identity.py`), and `EvidenceAggregator`.
  - **Restaurant Pipeline (`app/restaurant/`)**: Tenant-isolated branch menu matching, effective-dated `RecipeVersion` selection, cross-contact records, and unregistered fallback (`fallback.py`) with optional OpenRouter/Brave public recipe candidates + staff questions.
- **Shared Allergen Engine (`app/engine/`)**: Multi-stage normalization (`normalize.py`) -> NER (`ner.py`) -> KnowledgeBase concept/FoodOn/ontology traversal (`knowledge.py`) -> Evidence preparation, freshness, completeness, and conflict fusion (`assess.py`) -> 6-rule deterministic decision (`rules.py`) -> Guarded explanation (`explain.py`: deterministic template + optional OpenRouter rewrite with regex safety validation).
- **Community, Indian Platform & Governance**: Community reports (10-state lifecycle), Community knowledge sharing (Workflow B), four-eyes Knowledge Proposals with regression gate (`app/knowledge/workflow.py`), Reviewer recommendation role (`app/api/routes/reviewer.py`), and Admin monitoring/traces/audit.

## 5. Safety Principles & The 4 Outcomes
Every allergen assessment returns one of four outcomes per allergen (and `overall_outcome` = most severe):
1. `PRESENT` (Rule R1)
2. `POSSIBLE_CROSS_CONTACT` (Rule R2)
3. `UNKNOWN` (Rules R3, R4, R6)
4. `NOT_LISTED_IN_VERIFIED_RECORDS` (Rule R5 — **never "safe"**)

**Core Safety Invariants:**
- LLMs (`OpenRouterService`) **never** execute inside `assess()`, cannot alter outcomes, confidence, `SOURCE_POLICY`, or verified records, and LLM explanations are rejected in favor of the deterministic template if any safety claim (`"safe to eat"`, `"allergen-free"`, `"no risk"`, etc.) is detected or a user allergen is omitted.
- Fuzzy, OCR-correction, and semantic matches may **add** an allergen finding (with `needs_confirmation=True`), but **never** convert unknown text into `no_known_allergen`.
- Unverified sources (public recipes, community reports, unverified restaurant records, AI vision guesses) can **never** support `NOT_LISTED_IN_VERIFIED_RECORDS`.

## 6. Current Implementation Status & Major Limitations
- **Fully Implemented & Core-Verified:** Deterministic allergen engine, 52-check release gate (`PASSED` 52/52 on 2026-12-11), React/TS frontend build (`0` errors on 2026-12-11), parallel packaged pipeline, restaurant dashboard & recipe versioning, role separation (`reviewer` vs `admin`), community intelligence (Workflows A & B), Indian ingredient/dish explorers, and Unicode Allergy Passport PDF.
- **Configuration-Dependent:** OpenRouter LLM features (explanations, OCR interpretation, vision, recipe AI assist, staff questions), local HTTP VLM, Brave web search, and live Tesseract OCR (requires `tesseract` binary).
- **Key Limitations & Gaps:**
  - Real-world OCR accuracy has **not** been measured on >= 50 real package photos (only 25 synthetic generated images exist).
  - Evaluation datasets were author-written; `docs/expert-review-sheet.csv` awaits independent clinical/domain expert review.
  - India FSSAI regulatory list in `regulatory_lists` is seeded with `status=unverified`.
  - No clinical validation or user comprehension study has been conducted.
  - Login throttling, photo-job semaphores, WebSocket `ConnectionManager`, and circuit breakers are in-memory per worker process (no Redis).
  - Local PostgreSQL `allergyguard_test` authentication failed during this audit, blocking live DB-backed `pytest` execution on this host.

## 7. Quick Reference to Detailed Files
- Features & Statuses: `02_COMPLETE_FEATURE_INVENTORY.md`, `18_FEATURE_STATUS_MATRIX.csv`
- Architecture & Diagrams: `03_SYSTEM_ARCHITECTURE.md`, `05_END_TO_END_WORKFLOWS.md`
- AI/ML & Safety: `04_AI_ML_NLP_AND_ALGORITHMS.md`, `09_FOOD_ALLERGY_SAFETY_AND_SECURITY.md`
- APIs & DB: `06_API_REFERENCE.md`, `07_DATABASE_AND_KNOWLEDGE_MODEL.md`
- Research, Testing & Gaps: `10_RESEARCH_AND_EVALUATION.md`, `11_TESTING_AND_RUNTIME_VERIFICATION.md`, `12_IMPLEMENTATION_GAPS_AND_ROADMAP.md`
- Discrepancies & Viva: `15_DOCUMENTATION_DISCREPANCIES.md`, `17_ACADEMIC_AND_VIVA_REFERENCE.md`
