# 02 — Complete Project Architecture

## 1. What AllergyGuard Is
AllergyGuard is a full-stack, evidence-based food allergen information system for packaged foods and restaurant dishes. Its core design principle is **asymmetric safety**: it reports available evidence and explicit uncertainty across four fixed outcomes (`PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, `NOT_LISTED_IN_VERIFIED_RECORDS`) and **never** certifies food as "safe" or "allergen-free."

## 2. Real-World Problem & Intended Users
- **Problem:** People with food allergies face hidden derivatives (e.g., sodium caseinate → casein → milk), OCR/spelling noise on package labels, unverified public recipes, stale restaurant records, and ambiguous cross-contact risks. Simple keyword lookup tools miss derived allergens and treat missing data as safe.
- **Intended Users:**
  1. **Customers** (`role=customer`): Store allergy profiles (15 standard EU/US/IN allergens + custom terms), check packaged foods (photo/barcode/name), restaurant dishes (registered branch menus or unregistered fallback), or pasted ingredient lists, review history, and submit feedback.
  2. **Restaurant Staff** (`role=restaurant` with `owner`, `manager`, or `staff` membership): Manage branches, menus, versioned recipes with effective dates, cross-contact records, team members, customer feedback, and uncertain dish-match review queues.
  3. **Knowledge Administrators & Reviewers** (`role=admin`): Monitor system metrics, traces, and source adapter health; manage approved manufacturer domains; resolve review queues and unresolved ingredients; and propose/approve versioned knowledge-base changes (four-eyes workflow gated by graph validation and the safety benchmark).

## 3. Actual Technology Stack (Verified)

| Layer | Technology | Version / Evidence | Purpose |
|---|---|---|---|
| **Backend API** | FastAPI + Uvicorn | `fastapi==0.162.0`, `uvicorn==0.54.0` (`backend/requirements.txt`) | REST API, multipart upload, OpenAPI schema |
| **Database & ORM** | PostgreSQL 16 + SQLAlchemy + Alembic | `postgres:16-alpine` (`docker-compose.yml`), `sqlalchemy==2.1.6`, `alembic==1.20.1`, `psycopg==3.3.6` | 29-table relational persistence + transactional migrations |
| **Auth & Security** | PyJWT + bcrypt | `PyJWT==2.15.0`, `bcrypt==5.0.0` (`app/core/security.py`) | HS256 JWTs, bcrypt password hashing, per-process login throttling |
| **OCR & Barcode** | Tesseract OCR + pytesseract + zxing-cpp + Pillow + NumPy | `pytesseract==0.3.13`, `zxing-cpp==3.1.1`, `pillow==12.3.0` (`app/packaged/`) | Deskew, quality checks, EAN/UPC decoding, ingredient section extraction |
| **Normalization & Fuzzy** | RapidFuzz | `rapidfuzz==3.14.6` (`app/engine/normalize.py`) | Phrase/word fuzzy matching with configurable thresholds and margin |
| **Optional AI / Search** | Anthropic Claude SDK + Brave Search | `anthropic==2.3.0` (`app/core/llm.py`, `app/sources/web.py`) | Optional LLM explanation rewrite (with forbidden-claim regex guard), vision identification, public recipe fallback |
| **Frontend** | React 19 + TypeScript + Vite + React Router | `react==19.3.1`, `typescript==5.9.3`, `vite==7.3.7`, `react-router-dom==7.18.5` (`frontend/package.json`) | SPA served via Nginx (`nginx:1.27-alpine`) |
| **Testing & CI** | pytest + Playwright + GitHub Actions | `pytest==9.2.0` (`.github/workflows/ci.yml`) | 21 test files, 52-check safety gate, E2E browser scripts |

## 4. Complete System Architecture

```mermaid
flowchart LR
  subgraph Browser["React 19 + TypeScript SPA (Nginx :8080)"]
    C[Customer Pages<br/>Packaged / Restaurant / Text / History / Profile / Feedback]
    D[Restaurant Dashboard<br/>Menu / Recipe Editor / Feedback / Review / Team / Audit]
    A[Admin Console<br/>Metrics / Review / Unresolved / Sources / Sites / Traces / Audit]
  end

  subgraph API["FastAPI Service (:8000)"]
    MW[RequestContextMiddleware<br/>X-Request-ID, Security Headers, no-store]
    AUTH[Auth & Tenant Deps<br/>JWT HS256, Role & RestaurantAccess]
    PP[Packaged Pipeline<br/>app/packaged/pipeline.py]
    RP[Restaurant Pipeline<br/>app/restaurant/pipeline.py]
    SRC[Source Adapters<br/>app/sources/* + Retry + Circuit Breaker]
    ENG[Shared Allergen Engine<br/>normalize -> concept map -> fuse -> R1-R6]
    KB[Knowledge Layer<br/>184 concepts, 93 FoodOn IDs, 4-eyes workflow]
    EXP[Explanation<br/>Deterministic template / guarded Claude]
    OBS[Observability & Limits<br/>JSON event logs, image_job semaphore, metrics]
  end

  DB[(PostgreSQL 16<br/>29 tables, Alembic 0001-0002)]
  OFF[Open Food Facts API]
  WEB[Manufacturer Pages / Brave Search]
  LLM[Anthropic Claude API - Optional]
  TES[Tesseract OCR + zxing-cpp]

  C & D & A -->|/api/*| MW --> AUTH
  AUTH --> PP & RP
  PP --> TES
  PP & RP --> SRC
  SRC --> OFF & WEB
  PP & RP --> ENG
  ENG --> KB
  ENG --> EXP -.-> LLM
  PP & RP & ENG & KB & OBS --> DB
```

## 5. End-to-End Data Flow (Image/Input to Final Result)
1. **Request Entry:** Client sends request to `/api/analyze/text`, `/api/analyze/packaged`, or `/api/analyze/restaurant` with `Authorization: Bearer <JWT>`. `RequestContextMiddleware` assigns `X-Request-ID` and attaches security/cache headers.
2. **Auth & Profile Load:** `CurrentCustomer` verifies JWT (`sub`, `exp`, active user, `role == customer`) and loads `CustomerAllergy` + `CustomerCustomAllergy` from PostgreSQL.
3. **Pipeline Execution:**
   - **Packaged (`run_packaged_pipeline`):** Validates up to 3 images (`MAX_UPLOAD_MB=10`, `MAX_PIXELS=60M`, JPEG/PNG/WebP), acquires an `image_job` semaphore slot, decodes barcodes (`zxing-cpp`), runs deskew + Tesseract OCR (`OMP_THREAD_LIMIT=1`), queries `OpenFoodFactsAdapter` (with 6h cache, retry/circuit breaker, and `product_snapshots` fallback), and optionally queries `ManufacturerPageAdapter` / `WebSearchAdapter` with strict product-identity checks.
   - **Restaurant (`run_restaurant_pipeline`):** Resolves `Restaurant` + active `Branch`, matches `MenuItem` (exact ID, fuzzy name, or capped photo guess), selects the `RecipeVersion` effective at `utcnow()`, loads `CustomerReportsAdapter` for that version, or falls back to `PublicRecipeAdapter` (if unregistered/unmatched).
4. **Shared Engine (`assess()` in `app/engine/assess.py`):**
   - **Normalization (`normalize_ingredients`):** Cleans text, applies OCR confusion correction (photos only), spelling normalization, alias lookup, RapidFuzz matching (safety rule: guesses may only add allergens), and compound/bracket/incomplete-list parsing.
   - **Concept Mapping & Graph Traversal (`KnowledgeBase`):** Maps terms to concepts (`food_source`, `ingredient`, `derivative`, `protein`, `additive`, `prepared_food`, `general_term`), follows definite/possible relations (`derived_from`, `contains_protein`, `contains_component`, `is_a`, `is_regulated_as`), applies look-alike exclusions, and propagates allergen hierarchy (e.g., `wheat` → `gluten`).
   - **Source Eligibility & Fusion:** Evaluates each source against `SOURCE_POLICY` (verification, identity confidence >= 0.7, reading confidence >= 0.6, completeness, freshness, zero unresolved/incomplete items) and detects concept-level list mismatches and cross-contact disagreements.
   - **Decision Rules (`R1`–`R6`):** Evaluates each allergen in the user's profile independently (first match wins) and records provenance, basis, conflict IDs, and stage timings.
5. **Explanation & Persistence:** Generates deterministic `template_explanation()` (optionally rewritten by Claude with regex safety-claim rejection), stores `Assessment` in PostgreSQL (without photos), queues unresolved/review items in background, emits one PII-free `analysis.completed` JSON log, and returns `AnalysisResult`.
