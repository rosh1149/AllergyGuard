# AllergyGuard — Complete Project Knowledge Base

> **Consolidated Reference** · Snapshot: `main` @ `60e820e` (`2026-12-03`) · Audited: `2026-12-11`

## Table of Contents
- [00 — Read Me First: AllergyGuard Project Knowledge Base](#00--read-me-first-allergyguard-project-knowledge-base)
- [01 — Project Master Context](#01--project-master-context)
- [02 — Complete Feature Inventory](#02--complete-feature-inventory)
- [03 — System Architecture](#03--system-architecture)
- [04 — AI, ML, NLP, and Algorithms Audit](#04--ai-ml-nlp-and-algorithms-audit)
- [05 — End-to-End Workflows](#05--end-to-end-workflows)
- [06 — API Reference (Verified Route Inventory)](#06--api-reference-verified-route-inventory)
- [07 — Database and Knowledge Model](#07--database-and-knowledge-model)
- [08 — Frontend and Role Workflows](#08--frontend-and-role-workflows)
- [09 — Food-Allergy Safety and Security Audit](#09--food-allergy-safety-and-security-audit)
- [10 — Research and Evaluation Audit](#10--research-and-evaluation-audit)
- [11 — Testing and Runtime Verification](#11--testing-and-runtime-verification)
- [12 — Implementation Gaps and Roadmap](#12--implementation-gaps-and-roadmap)
- [13 — External Services and Deployment](#13--external-services-and-deployment)
- [14 — Repository File Map](#14--repository-file-map)
- [15 — Documentation Discrepancy Register](#15--documentation-discrepancy-register)
- [16 — Chronological Implementation History](#16--chronological-implementation-history)
- [17 — Academic and Viva Reference](#17--academic-and-viva-reference)
- [ChatGPT Project Instructions for AllergyGuard](#chatgpt-project-instructions-for-allergyguard)

---

# 00 — Read Me First: AllergyGuard Project Knowledge Base

## 1. Purpose of This Knowledge Base
This directory (`project-knowledge-base/`) is a comprehensive, evidence-based technical reference for **AllergyGuard**, generated from a full repository audit on **2026-12-11**. It is designed to be uploaded into a ChatGPT Project (or used by any AI coding/research assistant) as a persistent source of truth for:

- Software architecture, API, database, and frontend discussions
- Future feature development, debugging, and coding-agent prompts
- Academic project reports, research papers, project demos, and viva/examiner Q&A
- AI/ML methodology and food-allergy safety boundary reviews
- Identification of implementation gaps, documentation discrepancies, and verification blockers

## 2. Repository Snapshot

| Attribute | Verified Value |
|---|---|
| **Repository** | `AllergyGuard` (`https://github.com/rosh1149/allergyguard`) |
| **Branch** | `main` (up to date with `origin/main`) |
| **HEAD Commit** | `60e820e4cbdf8766949e4bb5c0f17563cd543785` (`60e820e`) |
| **Latest Commit Date** | `2026-12-03 19:26:24 +0530` (commit message: `engine`) |
| **Audit Date** | `2026-12-11` |
| **Working Tree Status** | Clean (`nothing to commit, working tree clean`), 375 tracked files |
| **Local Untracked/Ignored Artifacts** | `.env`, `.pytest_cache/`, `backend/.pytest_cache/`, `backend/backend-test-logs.txt`, `frontend/dist/`, `frontend/node_modules/`, `frontend/tsconfig.tsbuildinfo`, `__pycache__/` |
| **Deployed State** | Not inspected or assumed to match local `HEAD` (`render.yaml` + `frontend/vercel.json` exist for Render/Vercel) |

## 3. Evidence & Truth Hierarchy
Every technical claim in this knowledge base follows a strict hierarchy:

1. **Reproducible runtime behavior** (executed during this audit: `python -m app.evaluation`, `npm run typecheck && npm run build`, non-DB `pytest` runs).
2. **Current executable source code and actual integration paths** (`backend/app/`, `frontend/src/`).
3. **Database models and applied migrations** (`backend/app/models/`, `backend/migrations/versions/0001`–`0009`).
4. **Automated tests and actual execution results** (`backend/tests/`).
5. **Current configuration and dependency manifests** (`backend/requirements.txt`, `frontend/package.json`, `.env.example`, `docker-compose.yml`, `render.yaml`).
6. **Existing technical documentation** (`README.md`, `SECURITY.md`, `docs/`).
7. **Historical implementation reports** (`audit-report/01`–`51`, root `*_REPORT.md` files).
8. **Roadmaps, proposals, and planned requirements**.

Where historical documentation conflicts with current source code (e.g., Anthropic/Gemini references vs. the current OpenRouter LLM layer, or older table/concept counts), the **discrepancy is explicitly documented** in `15_DOCUMENTATION_DISCREPANCIES.md` and the current source code takes precedence.

## 4. Implementation & Verification Classifications
Every feature in `02_COMPLETE_FEATURE_INVENTORY.md` and `18_FEATURE_STATUS_MATRIX.csv` carries two independent classifications:

### Implementation Statuses
- `FULLY_IMPLEMENTED`: Exists and is integrated into the application workflow for its defined scope.
- `PARTIALLY_IMPLEMENTED`: Exists, but key components, integration, validation, or intended scope are incomplete.
- `IMPLEMENTED_BUT_NOT_INTEGRATED`: Functional code exists but is not connected to the intended workflow.
- `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT`: Exists, but requires optional API keys, external services, or local binaries (e.g., `OPENROUTER_API_KEY`, `WEB_SEARCH_API_KEY`, `tesseract`, `LOCAL_VISION_SERVICE_URL`).
- `STUB_OR_PLACEHOLDER`: Scaffolding, mock behavior, or incomplete placeholder only.
- `PLANNED_NOT_IMPLEMENTED`: Documented/proposed without meaningful current implementation.
- `NOT_IMPLEMENTED`: Required capability absent from the repository.
- `DEPRECATED_OR_REPLACED`: Previously existed or was documented, now replaced (e.g., Anthropic Claude, Google Gemini SDK).
- `UNABLE_TO_VERIFY`: Insufficient evidence to determine status reliably.

### Verification Statuses
- `Runtime verified`
- `Automated integration test verified`
- `Unit test verified`
- `Mock tested only`
- `Static source inspection only`
- `Historical test result only`
- `Test failed`
- `Not tested`
- `Verification blocked`

## 5. Important Audit Limitations
1. **PostgreSQL Integration Tests Blocked Locally:** Port `5432` was listening on the Windows audit host, but `allergyguard_test` rejected connections with `FATAL: password authentication failed for user "allergyguard"`. Consequently, DB-backed `pytest` suites could not be re-executed during this audit (historical CI/Docker results exist in `audit-report/` and `OPENROUTER_IMPLEMENTATION_REPORT.md`, and are labeled as historical).
2. **Tesseract Binary Absent on Windows Audit Host:** `where.exe tesseract` found no binary on PATH; OCR unit/mock tests and evaluation-gate tests ran where mocked or non-binary-dependent, while live image OCR depends on Tesseract (`tesseract-ocr` in Docker/CI).
3. **No Live External Paid/Keyed API Calls:** `OPENROUTER_API_KEY` and `WEB_SEARCH_API_KEY` were not invoked against live external endpoints during this audit.
4. **No Clinical or Real-World Food Safety Validation:** AllergyGuard is a record- and label-checking decision-support tool. It **never guarantees food is safe to consume**.

## 6. File Guide
- `01_PROJECT_MASTER_CONTEXT.md`: Self-contained executive reference for general ChatGPT discussions.
- `02_COMPLETE_FEATURE_INVENTORY.md`: Detailed inventory of all 98 identified features (`AG-*` IDs).
- `03_SYSTEM_ARCHITECTURE.md`: Verified architecture, Mermaid diagrams, and GitDiagram reconciliation.
- `04_AI_ML_NLP_AND_ALGORITHMS.md`: Exact algorithms, OCR, RapidFuzz, NER, SentenceTransformer/TF-IDF, FoodOn, and OpenRouter LLM reconciliation.
- `05_END_TO_END_WORKFLOWS.md`: 17 end-to-end workflows with Mermaid sequence diagrams.
- `06_API_REFERENCE.md`: All 142 registered API endpoints (141 HTTP + 1 WebSocket).
- `07_DATABASE_AND_KNOWLEDGE_MODEL.md`: All 48 SQLAlchemy tables, 8 Alembic migrations, and Mermaid ER diagram.
- `08_FRONTEND_AND_ROLE_WORKFLOWS.md`: React 19 SPA routes, roles, i18n, and UX details.
- `09_FOOD_ALLERGY_SAFETY_AND_SECURITY.md`: 4-outcome safety rules, LLM guardrails, RBAC, tenant isolation, and security boundaries.
- `10_RESEARCH_AND_EVALUATION.md`: Datasets, baselines, ablations, held-out metrics, and limitations.
- `11_TESTING_AND_RUNTIME_VERIFICATION.md`: Exact commands run during this audit and historical test evidence.
- `12_IMPLEMENTATION_GAPS_AND_ROADMAP.md`: Prioritized gap analysis (`P0`–`P3`).
- `13_EXTERNAL_SERVICES_AND_DEPLOYMENT.md`: Open Food Facts, OpenRouter, Brave Search, Openverse/Wikimedia, Docker, Render, Vercel, CI.
- `14_REPOSITORY_FILE_MAP.md`: Complete module-by-module source map.
- `15_DOCUMENTATION_DISCREPANCIES.md`: Reconciled conflicts between older docs/reports and current code.
- `16_IMPLEMENTATION_HISTORY.md`: Chronological evolution from foundation through `60e820e`.
- `17_ACADEMIC_AND_VIVA_REFERENCE.md`: Research contributions, baseline comparisons, and examiner Q&A.
- `18_FEATURE_STATUS_MATRIX.csv`: Machine-readable feature matrix.
- `19_PROJECT_FACTS.json`: Machine-readable structured facts.
- `20_CHATGPT_PROJECT_INSTRUCTIONS.md`: Ready-to-paste ChatGPT Project system instructions.
- `ALLERGYGUARD_COMPLETE_KNOWLEDGE_BASE.md`: Single consolidated Markdown file for one-file upload.

---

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

---

# 02 — Complete Feature Inventory

Every feature identified across the AllergyGuard repository (`60e820e`) is assigned a unique ID (`AG-*`), one primary **Implementation Status**, and one **Verification Status**.

## Summary Counts
- **Total Features Identified:** **78**
- **By Implementation Status:**
  - `FULLY_IMPLEMENTED`: **58**
  - `PARTIALLY_IMPLEMENTED`: **8**
  - `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT`: **10**
  - `DEPRECATED_OR_REPLACED`: **2**
- **By Verification Status:**
  - `Historical test result only`: **32**
  - `Unit test verified`: **13**
  - `Static source inspection only`: **11**
  - `Mock tested only`: **10**
  - `Runtime verified`: **10**
  - `Not tested`: **2**

## A. Authentication & User Management (10)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-AUTH-001` | Customer Registration + Required Allergy Profile | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/auth.py:register_customer`, `services/users.py`, `pages/Auth.tsx`, `test_security.py` |
| `AG-AUTH-002` | Restaurant Owner Registration | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/auth.py:register_restaurant`, `services/users.py:create_restaurant_owner`, `pages/Auth.tsx` |
| `AG-AUTH-003` | JWT HS256 Login & Brittle-Force Lockout | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/auth.py:login`, `core/security.py`, `core/throttle.py` (5 fails / 15m, per-process) |
| `AG-AUTH-004` | Stateless Logout & Token Non-Revocation | `PARTIALLY_IMPLEMENTED` | `Static source inspection only` | `auth/AuthContext.tsx:logout` clears localStorage; `core/security.py` has no server-side revocation |
| `AG-AUTH-005` | Allergy Profile Editing & Custom Allergens | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/profile.py`, `models/user.py`, `pages/customer/Profile.tsx` |
| `AG-AUTH-006` | Role-Based Access Control (4 User Roles) | `FULLY_IMPLEMENTED` | `Unit test verified` | `api/deps.py` (`customer`, `restaurant`, `reviewer`, `admin`), `test_role_separation_workflows_pdf.py` |
| `AG-AUTH-007` | Restaurant Tenant Isolation & 404 Non-Member Masking | `FULLY_IMPLEMENTED` | `Historical test result only` | `api/deps.py:RestaurantAccess` (`ANY_MEMBER`, `EDITORS`, `OWNERS`), `test_step_e.py` |
| `AG-AUTH-008` | Account Deletion (Password-Confirmed) | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/account.py:delete_my_account` (preserves restaurant feedback anonymized) |
| `AG-AUTH-009` | Personal Data Export (`/api/me/export`) | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/account.py:export_my_data`, `test_location.py` |
| `AG-AUTH-010` | Admin User Role Management | `FULLY_IMPLEMENTED` | `Unit test verified` | `routes/reviewer.py:admin_list_users`, `admin_update_user_role`, `test_role_separation_workflows_pdf.py` |

## B. Packaged-Food Analysis (12)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-PKG-001` | Barcode Decoding (0°/90°/270° + GTIN Check) | `FULLY_IMPLEMENTED` | `Unit test verified` | `packaged/barcode.py:scan_image_barcodes`, `valid_gtin`, `test_packaged_parallel_pipeline.py` |
| `AG-PKG-002` | Manual Barcode & Product Name Search | `FULLY_IMPLEMENTED` | `Mock tested only` | `routes/packaged.py`, `packaged/orchestrator.py`, `packaged/identity.py` |
| `AG-PKG-003` | Multi-Photo Upload Validation & Bomb Protection | `FULLY_IMPLEMENTED` | `Unit test verified` | `packaged/images.py:load_image`, `routes/packaged.py:load_uploads` (<=3, 10MB, 60MP) |
| `AG-PKG-004` | SHA-256 Photo Deduplication & Idempotency-Key | `FULLY_IMPLEMENTED` | `Unit test verified` | `packaged/images.py:deduplicate_loaded_images`, `routes/packaged.py:_IDEMPOTENCY_CACHE`, `test_ocr_and_dedup.py` |
| `AG-PKG-005` | Parallel-First Async Orchestrator | `FULLY_IMPLEMENTED` | `Unit test verified` | `packaged/orchestrator.py:orchestrate_packaged_processing`, `test_packaged_parallel_pipeline.py` |
| `AG-PKG-006` | Tesseract OCR & Ingredient-Section Extraction | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `packaged/ocr.py:run_ocr_with_provenance` (requires `tesseract` binary; absent on Windows audit host) |
| `AG-PKG-007` | Open Food Facts Adapter + Cache + Circuit Breaker | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `packaged/off.py`, `sources/open_food_facts.py` (requires network access to `world.openfoodfacts.org`) |
| `AG-PKG-008` | Product Snapshots & Reformulation Detection | `FULLY_IMPLEMENTED` | `Historical test result only` | `packaged/snapshots.py`, `models/evidence.py:ProductSnapshot`, `routes/history.py:_outdated` |
| `AG-PKG-009` | Approved Manufacturer Site Evidence | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `sources/web.py:ManufacturerPageAdapter`, `models/evidence.py:ManufacturerSite` |
| `AG-PKG-010` | Brave Web Search Adapter | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `sources/web.py:WebSearchAdapter` (requires `WEB_SEARCH_API_KEY`) |
| `AG-PKG-011` | Conditional Vision Escalation (`OpenRouter` / `local_http`) | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `packaged/vision.py:should_escalate_to_vision`, `OpenRouterVisionProvider`, `LocalHttpVisionProvider` |
| `AG-PKG-012` | Authoritative `IdentityResolver` (4 States) | `FULLY_IMPLEMENTED` | `Unit test verified` | `packaged/identity.py:IdentityResolver` (`CONFIRMED`, `PROBABLE`, `AMBIGUOUS`, `UNIDENTIFIED`) |

## C. Restaurant Analysis & Dashboard (11)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-RST-001` | Public Restaurant Search & Haversine Nearby Ranking | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/public.py`, `core/geo.py`, `test_location.py` |
| `AG-RST-002` | Registered Branch Menu Matching (Name + Photo Cap) | `FULLY_IMPLEMENTED` | `Historical test result only` | `restaurant/pipeline.py:_match_dish` (`PHOTO_ONLY_CAP=0.6`), `test_restaurant_pipeline.py` |
| `AG-RST-003` | Immutable `RecipeVersion` & Scheduled `effective_from` | `FULLY_IMPLEMENTED` | `Historical test result only` | `restaurant/recipes.py`, `models/restaurant.py:RecipeVersion` |
| `AG-RST-004` | Separate Cross-Contact Records & Review Flag | `FULLY_IMPLEMENTED` | `Historical test result only` | `models/restaurant.py:CrossContactRecord`, `cross_contact_reviewed` |
| `AG-RST-005` | Unregistered Restaurant Fallback & Staff Questions | `FULLY_IMPLEMENTED` | `Mock tested only` | `restaurant/fallback.py:staff_questions`, `public_recipe_candidates` |
| `AG-RST-006` | Restaurant Dish Vision (`OpenRouter`) | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `restaurant/vision.py:identify_dish` (requires `OPENROUTER_API_KEY`) |
| `AG-RST-007` | Recipe AI Draft Assistant (`/menu/ai-assist`) | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `routes/restaurants.py:ai_assist_recipe` (OpenRouter + deterministic fallback) |
| `AG-RST-008` | Restaurant Dashboard (Overview, Branches, Menu, Team, Audit) | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/restaurants.py`, `pages/dashboard/*.tsx`, `test_dashboard.py` |
| `AG-RST-009` | Restaurant Unresolved Dish Review Queue | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/review.py:restaurant_list`, `pages/dashboard/Review.tsx` |
| `AG-RST-010` | Legacy Customer Feedback & Clarification Workflow | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/feedback.py`, `restaurant/feedback.py`, `test_feedback.py` |
| `AG-RST-011` | Staff Ingredient Allergen Pre-Check (`/ingredients/check`) | `FULLY_IMPLEMENTED` | `Static source inspection only` | `routes/restaurants.py:check_ingredients` |

## D. Shared Allergen Engine & AI/NLP (12)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-ENG-001` | Deterministic 4-Outcome Engine (`R1–R6`) | `FULLY_IMPLEMENTED` | `Runtime verified` | `engine/assess.py:assess`, `_decide`, `engine/rules.py`, `python -m app.evaluation` (52/52) |
| `AG-ENG-002` | Multi-Stage Text Cleaning & Compound Parsing | `FULLY_IMPLEMENTED` | `Runtime verified` | `engine/normalize.py:clean`, `parse_ingredients`, `test_normalization.py` |
| `AG-ENG-003` | Label-Only OCR Confusion Correction | `FULLY_IMPLEMENTED` | `Runtime verified` | `engine/normalize.py:ocr_correct`, `OCR_CONFUSIONS` |
| `AG-ENG-004` | Curated Spelling & Synonym/Exclusion Matching | `FULLY_IMPLEMENTED` | `Runtime verified` | `seed/spelling_data.py` (68 pairs), `seed/allergen_data.py` (15 allergens) |
| `AG-ENG-005` | RapidFuzz Fuzzy Matching (Cautious-Only Rule) | `FULLY_IMPLEMENTED` | `Runtime verified` | `engine/normalize.py:fuzzy_candidates` |
| `AG-ENG-006` | Hybrid Ingredient NER (Regex + Lexicon + Ontology) | `FULLY_IMPLEMENTED` | `Unit test verified` | `engine/ner.py:extract_entities`, `test_ai_ml_enhancements.py` |
| `AG-ENG-007` | Semantic Matching (`SentenceTransformer` + TF-IDF Fallback) | `FULLY_IMPLEMENTED` | `Unit test verified` | `engine/semantic.py:SemanticIndex`, `test_ai_ml_enhancements.py` |
| `AG-ENG-008` | Ontology & FoodOn Graph Traversal (`MAX_DEPTH=6`) | `FULLY_IMPLEMENTED` | `Runtime verified` | `engine/knowledge.py:KnowledgeBase`, `seed/concept_data.py` (209 concepts, 173 relations, 93 FoodOn IDs) |
| `AG-ENG-009` | Evidence Fusion, Freshness & Conflict Detection | `FULLY_IMPLEMENTED` | `Runtime verified` | `engine/assess.py:_prepare`, `_conflicts` |
| `AG-ENG-010` | Guarded Explanation (`template` + OpenRouter Rewrite) | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Unit test verified` | `engine/explain.py`, `core/llm.py:generate_explanation`, `test_openrouter_llm.py` |
| `AG-ENG-011` | OpenRouter OCR Ingredient Interpretation | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `core/llm.py:interpret_ocr_ingredients`, `packaged/pipeline.py`, `test_openrouter_llm.py` |
| `AG-ENG-012` | Manual Text Analysis Endpoint (`/api/analyze/text`) | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/analyze.py`, `sources/label.py`, `pages/customer/TextCheck.tsx` |

## E. Indian Food-Allergy Platform (9)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-IND-001` | Indian Ingredient Dictionary (28 items, en/mr/hi) | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/indian_platform.py`, `seed/indian_seed.py`, `pages/indian/ExploreIngredients.tsx` |
| `AG-IND-002` | Indian Regional Dish Explorer (31 dishes, en/mr/hi) | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/indian_platform.py`, `seed/indian_seed.py`, `pages/indian/ExploreDishes.tsx` |
| `AG-IND-003` | Hidden Ingredient Detector | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/indian_platform.py:hidden_detector`, `services/indian_platform.py` |
| `AG-IND-004` | Restaurant Question Assistant & Product Comparison | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/indian_platform.py`, `pages/indian/ToolsPages.tsx` |
| `AG-IND-005` | Learning Mode (10 Modules) & 15 Awareness Cards | `FULLY_IMPLEMENTED` | `Historical test result only` | `seed/learning_data.py`, `seed/indian_seed.py`, `pages/indian/LearningAndAwareness.tsx` |
| `AG-IND-006` | Personal Allergy Passport & Revocable Share Tokens | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/indian_platform.py`, `models/indian_platform.py`, `pages/indian/AllergyPassportPage.tsx` |
| `AG-IND-007` | Unicode Allergy Passport PDF (`en`, `mr`, `hi`) | `FULLY_IMPLEMENTED` | `Unit test verified` | `services/passport_pdf.py:build_passport_pdf`, `test_role_separation_workflows_pdf.py` (3/3) |
| `AG-IND-008` | India FSSAI Regulatory List Verification | `PARTIALLY_IMPLEMENTED` | `Static source inspection only` | `seed/regulatory_data.py` (`IN` list marked `status=unverified`) |
| `AG-IND-009` | Multilingual Frontend UI (`en`, `mr`, `hi`) | `FULLY_IMPLEMENTED` | `Runtime verified` | `frontend/src/i18n/` (`en.ts`, `mr.ts`, `hi.ts`), `npm run build` passed |

## F. Community Intelligence, Images & Realtime (7)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-COM-001` | Workflow A: 10-State Community Reports & Moderation | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/community.py`, `community/service.py`, `test_community_intelligence_e2e.py` |
| `AG-COM-002` | Workflow B: Community Knowledge Sharing & Reactions | `FULLY_IMPLEMENTED` | `Unit test verified` | `routes/community_sharing.py`, `models/community.py:CommunityContribution`, `test_role_separation_workflows_pdf.py` |
| `AG-COM-003` | Restaurant/Dish Follows & Notifications | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/community.py`, `components/NotificationBell.tsx` |
| `AG-COM-004` | Transactional `DomainEvent` + WebSocket `/api/ws` | `PARTIALLY_IMPLEMENTED` | `Historical test result only` | `realtime/manager.py:ConnectionManager` (single-worker in-memory) |
| `AG-COM-005` | Indian Platform Community Corrections | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/indian_platform.py`, `models/indian_platform.py:CommunityCorrection` |
| `AG-IMG-001` | Automatic Ingredient Image Discovery (Openverse/Wikimedia) | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Historical test result only` | `images/discovery.py`, `images/providers.py`, `test_ingredient_image_discovery.py` |
| `AG-IMG-002` | Botanical SVG Fallback Stickers & Admin Image Upload | `FULLY_IMPLEMENTED` | `Static source inspection only` | `images/stickers.py`, `routes/ingredient_images.py` |

## G. Governance, Administration & History (7)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-ADM-001` | Four-Eyes Knowledge Proposals + Regression Gate | `FULLY_IMPLEMENTED` | `Historical test result only` | `knowledge/workflow.py`, `seed/kb_regression.py`, `test_knowledge.py` |
| `AG-ADM-002` | Reviewer Role & Recommendation Workflow (`/reviewer`) | `FULLY_IMPLEMENTED` | `Unit test verified` | `routes/reviewer.py`, `pages/reviewer/ReviewerDashboard.tsx`, `test_role_separation_workflows_pdf.py` |
| `AG-ADM-003` | Unresolved Ingredient Queue | `FULLY_IMPLEMENTED` | `Historical test result only` | `engine/service.py:record_unresolved`, `routes/knowledge.py` |
| `AG-ADM-004` | Admin Platform Metrics, Traces, Sources & Audit | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/admin.py`, `routes/review.py`, `pages/admin/AdminPages.tsx` |
| `AG-ADM-005` | Customer Assessment History & Outdated Detection | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/history.py:_outdated`, `pages/customer/History.tsx` |
| `AG-ADM-006` | Public Decision Matrix (`/api/knowledge/decision-matrix`) | `FULLY_IMPLEMENTED` | `Static source inspection only` | `routes/knowledge.py:45`, `engine/decision_matrix.py` |
| `AG-ADM-007` | Personal Data & Location Privacy Notice | `PARTIALLY_IMPLEMENTED` | `Static source inspection only` | `docs/LIMITATIONS.md:49` notes formal privacy notice still needed |

## H. Engineering, Evaluation & Deployment (8)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-INF-001` | Shared Multi-Worker State (Redis/PubSub) | `PARTIALLY_IMPLEMENTED` | `Static source inspection only` | Throttling, limits, caches, breakers & WS rooms are single-process only |
| `AG-INF-002` | Analysis Endpoint Rate Limiting | `PARTIALLY_IMPLEMENTED` | `Static source inspection only` | `SECURITY.md:101` leaves `/api/analyze/*` rate limiting to reverse proxy |
| `AG-INF-003` | Transactional Alembic Migrations (`0001`–`0008`) | `FULLY_IMPLEMENTED` | `Historical test result only` | `backend/migrations/versions/`, `db/migrate.py`, `test_migrations.py` |
| `AG-INF-004` | Docker Compose, Render & Vercel Configs | `FULLY_IMPLEMENTED` | `Static source inspection only` | `docker-compose.yml`, `render.yaml`, `frontend/vercel.json` |
| `AG-INF-005` | CI Pipeline + 52-Check Safety Release Gate | `FULLY_IMPLEMENTED` | `Runtime verified` | `.github/workflows/ci.yml`, `python -m app.evaluation` (`52/52` passed) |
| `AG-RES-001` | Real-World Label Photo OCR Evaluation (>=50 Photos) | `PARTIALLY_IMPLEMENTED` | `Not tested` | `evaluation/ocr_eval.py` ready; only 25 synthetic images tested (`docs/OCR_REAL_WORLD_EVALUATION.md`) |
| `AG-RES-002` | Independent Expert Review (`expert-review-sheet.csv`) | `PARTIALLY_IMPLEMENTED` | `Not tested` | 255 rows awaiting external reviewer verdicts (`docs/LIMITATIONS.md:20`) |
| `AG-RES-003` | Held-Out Frozen Benchmark & Ablation Suite | `FULLY_IMPLEMENTED` | `Runtime verified` | `evaluation/heldout/`, `test_heldout_frozen.py`, `docs/experiments/2026-10-31-final/` |

## K. Deprecated / Replaced Features (2)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-DEP-001` | Anthropic Claude Explanation Integration | `DEPRECATED_OR_REPLACED` | `Static source inspection only` | Replaced by Gemini then OpenRouter (`core/llm.py`) |
| `AG-DEP-002` | Google Gemini Developer API Integration | `DEPRECATED_OR_REPLACED` | `Static source inspection only` | Replaced by OpenRouter on `2026-12-02` (`OPENROUTER_IMPLEMENTATION_REPORT.md`) |

---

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

---

# 04 — AI, ML, NLP, and Algorithms Audit

## 1. Component Classification Matrix
AllergyGuard is a **hybrid deterministic-first system**. Deterministic rules, ontology traversal, and string matching form the authoritative core; pretrained embeddings and external LLMs are strictly advisory or guarded. **No neural network or ML model was trained from scratch for AllergyGuard.**

| Component | File(s) | Classification | Library / Model / Provider | Authoritative for Outcomes? |
|---|---|---|---|---|
| Allergen Assessment & Rules `R1–R6` | `engine/assess.py`, `engine/rules.py` | Deterministic rule-based algorithm | Pure Python | **Yes (100% authoritative)** |
| Evidence Fusion & Conflict Detection | `engine/assess.py` | Deterministic set/threshold logic | Pure Python (`LIST_MISMATCH_THRESHOLD = 0.5`) | **Yes** |
| Knowledge Graph & FoodOn Traversal | `engine/knowledge.py`, `seed/concept_data.py` | Ontology / knowledge-graph reasoning | Pure Python BFS/DFS (`MAX_DEPTH = 6`) | **Yes** |
| Text Cleaning & Compound Parsing | `engine/normalize.py`, `engine/text.py` | Deterministic rule-based NLP | Regex + bracket stack parser | **Yes** |
| OCR Error Correction | `engine/normalize.py` (`ocr_correct`) | Deterministic confusion-table search | 18-pair confusion table (`OCR_CONFUSIONS`) | Adds cautious finding only (`needs_confirmation=True`) |
| Fuzzy Ingredient Matching | `engine/normalize.py` (`fuzzy_candidates`) | String similarity algorithm | `rapidfuzz.fuzz.ratio` | Adds cautious finding only (`needs_confirmation=True`) |
| Hybrid Ingredient NER | `engine/ner.py` (`extract_entities`) | Rule-based + Lexicon + Ontology NER | Regex + `KnowledgeBase` lookup | Metadata / entity offsets (`ExtractedEntity`) |
| Semantic Ingredient Matching | `engine/semantic.py` (`SemanticIndex`) | Pretrained Deep Learning (optional) + Statistical NLP fallback | `sentence-transformers/all-MiniLM-L6-v2` (384-d) or NumPy TF-IDF n-gram | Adds cautious finding only (`needs_confirmation=True`) |
| Optical Character Recognition | `packaged/ocr.py` (`run_ocr`) | External OCR engine | Tesseract (`pytesseract`, `--psm 6`) | Label evidence (subject to confidence >= 0.6) |
| Barcode Decoding | `packaged/barcode.py` (`scan_image_barcodes`) | Computer vision / symbology decoder | `zxing-cpp` + GTIN check-digit math | Yes (physical barcode only) |
| Product & Dish Name Similarity | `core/similarity.py` (`name_similarity`) | String similarity algorithm | `max(Jaccard token overlap, SequenceMatcher ratio)` | Identity confidence scoring |
| Explanation Rewriting | `engine/explain.py`, `core/llm.py` | External LLM API (guarded) | OpenRouter (`openrouter/free` default) | **No** (validated & rejected if unsafe) |
| Packaged / Dish Vision | `packaged/vision.py`, `restaurant/vision.py`, `core/llm.py` | External Multimodal LLM / Local VLM HTTP | OpenRouter Vision or `local_http` (`SmolVLM2-2.2B-Instruct`) | **No** (advisory identity guess only) |
| OCR AI Interpretation, Recipe Assist, Staff Questions, Public Recipe Discovery | `core/llm.py`, `packaged/pipeline.py`, `restaurant/fallback.py`, `routes/restaurants.py` | External LLM API (with Pydantic validation) | OpenRouter (`openrouter/free`) + optional Brave Search | **No** (never alters outcomes or verified records) |

## 2. Detailed Algorithm Specifications

### 2.1 Multi-Stage Ingredient Normalization (`backend/app/engine/normalize.py`)
1. **Cleaning (`clean`)**: Unicode NFKC normalization, lowercase, strip `Ingredients:`/`Zutaten:`/`Ingrédients:` prefixes, remove trademark/noise symbols, remove percentages (`\d+%`), normalize `E 322` / `e-322` -> `e322`.
2. **Compound & Header Parsing (`parse_ingredients`)**: Splits on `,` / `;` / `. ` / ` and/or ` outside brackets `()[]{}`. Splits `head (inner)` and `class: inner`. Detects incomplete lists (`OPEN_ENDED_NOTE` for `etc`, `others`, `UNCLOSED_NOTE`, `EMPTY_NOTE`).
3. **OCR Correction (`ocr_correct`, `ocr=True` only)**: Applies 1-edit (and for words >= 5 chars, 2-edit) substitutions from `OCR_CONFUSIONS` (e.g., `l<->i`, `rn<->m`, `cl<->d`, `vv<->w`, `0->o`, `5->s`, `q<->g`). Accepted **only** when **exactly one** variant matches a known KB word (`confidence = 0.85`, `needs_confirmation = True`).
4. **Spelling (`apply_spelling`)**: Applies 68 curated spelling variants from `app/seed/spelling_data.py` (`confidence = 0.98`).
5. **Exact Synonym/Concept Lookup (`kb.resolve_item`)**: Longest non-overlapping alias match + allergen term match minus look-alike exclusions (`confidence = 1.0`).
6. **Fuzzy Matching (`fuzzy_candidates`)**: Uses `rapidfuzz.fuzz.ratio` against known phrases/words (`fuzzy_phrase_threshold = 90.0`, `fuzzy_word_threshold = 88.0`, `fuzzy_min_length = 5`, `fuzzy_margin = 3.0`).
7. **Semantic Matching (`SemanticIndex.query`)**: Queries dense embeddings or TF-IDF n-gram vectors (`semantic_threshold = 0.62`, `semantic_candidate_threshold = 0.25`, `semantic_margin = 0.03`).
8. **Asymmetric Safety Rule for Guesses (Stages 2, 6, 7)**: An inferred match (OCR correction, fuzzy, or semantic) is accepted **only if it links to an allergen** (cautious direction). If it points to a harmless ingredient, the item stays `unresolved` (`method="none"`) and the guess is stored only in `suggestion` / `candidates`.

### 2.2 Semantic Matching Math (`backend/app/engine/semantic.py`)
- **Primary Backend (`_SentenceTransformerEncoder`)**: Encodes all KB aliases and allergen synonyms using `sentence-transformers/all-MiniLM-L6-v2` on CPU with L2-normalized 384-d embeddings. Note: During this audit, `sentence-transformers` **was** installed and loaded weights (103 tensors) during `python -m app.evaluation`.
- **Fallback Backend (`_TfidfNgramEncoder`)**: Pure NumPy vectorizer extracting:
  - Whole words (`w:<word>`, weighted 2x)
  - Word bigrams (`bg:<w1>_<w2>`)
  - Padded character 3-, 4-, and 5-grams (`c3:`, `c4:`, `c5:`)
  - Sublinear TF-IDF weighting: $(1 + \ln(\text{tf})) \cdot \left(\ln\frac{1+N}{1+\text{df}} + 1\right)$, L2-normalized.
  - Cosine similarity = dot product `self.matrix @ q_vec[0]`.

### 2.3 Ontology & Concept Graph Traversal (`backend/app/engine/knowledge.py`)
- Directed graph over 209 `IngredientConcept` nodes and 173 `ConceptRelation` edges (`derived_from`, `is_source_of` inverted to `derived_from`, `is_a`, `contains_component`, `contains_protein` inverted to `protein_of`, `is_regulated_as`, `associated_with_allergen`).
- Multi-source proteins (e.g., `gluten` from `wheat`, `barley`, `rye`) are automatically downgraded to `certainty = "possible"`.
- Breadth/depth traversal up to `MAX_DEPTH = 6` computes `AllergenPath` chains with `certainty = "definite"` iff every edge on the path is `definite` and verified (`KnowledgeStatus` != `unverified`).
- **Homonyms** (`HOMONYMS`, e.g., `curd`): All meanings are preserved; allergens from any meaning are reported.
- **Allergen Hierarchy**: `wheat` -> `gluten` (`AllergenParent`). Child implies parent; parent without specific child leaves child as `possible`.

### 2.4 Hybrid Ingredient NER (`backend/app/engine/ner.py`)
Extracts non-overlapping character-offset spans (`IngredientEntity`) in 5 passes:
1. `QUANTITY`: Regex for percentages and weights (`\d+%`, `g`, `kg`, `mg`, `ml`, `oz`, `lb`).
2. `ADDITIVE`: Regex for `E`/`INS` codes (`e322`), resolved against `KnowledgeBase` for `concept_slug` & `foodon_id`.
3. `DERIVATIVE`: Regex for known milk/soy/wheat/peanut/nut/egg derivatives + `_infer_derivative_allergen()`.
4. `ALLERGEN_TERM` / `INGREDIENT` (via `KnowledgeBase` lexicon longest-match).
5. `INGREDIENT`: Remaining comma/semicolon-delimited segments.

### 2.5 Evidence Fusion & Decision Engine (`backend/app/engine/assess.py`, `rules.py`)
- **Identity & Source Thresholds**: `MIN_IDENTITY_CONFIDENCE = 0.7`, `MIN_SOURCE_CONFIDENCE = 0.6`, `LIST_MISMATCH_THRESHOLD = 0.5` (Jaccard concept-key overlap below 0.5 triggers `ingredient_difference` conflict and blocks absence).
- **Freshness**: `restaurant_record_max_age_days = 365`, `product_record_max_age_days = 1095`.
- **Decision Order (`_decide`)**: `R1` (`PRESENT`) > `R2` (`POSSIBLE_CROSS_CONTACT`) > `R3` (`UNKNOWN`: unverified/possible) > `R4` (`UNKNOWN`: free-from claim only) > `R5` (`NOT_LISTED_IN_VERIFIED_RECORDS`) > `R6` (`UNKNOWN`: fallback).

## 3. LLM Provider Reconciliation (Anthropic -> Gemini -> OpenRouter)
Historical documentation and root reports reference three different LLM providers. Verified current state in `backend/app/core/llm.py` and `backend/app/core/config.py`:

| Provider | Current Status | Evidence |
|---|---|---|
| **Anthropic Claude** (`claude-opus-5-5`, `ANTHROPIC_API_KEY`) | **DEPRECATED_OR_REPLACED** (removed from code & `requirements.txt`; stale mention remains in `README.md:122-125` and `docs/ARCHITECTURE.md:30,128`) | `0` matches in `backend/app/` |
| **Google Gemini** (`google-genai`, `gemini-2.5-flash`, `GEMINI_API_KEY`) | **DEPRECATED_OR_REPLACED** (migrated to OpenRouter on `2026-12-02` per `OPENROUTER_IMPLEMENTATION_REPORT.md`) | `0` matches in non-markdown code |
| **OpenRouter** (`OpenRouterService` in `backend/app/core/llm.py`) | **CURRENTLY IMPLEMENTED** (default `llm_provider="openrouter"`, `openrouter_model="openrouter/free"`, `openrouter_enabled=True`) | `backend/app/core/llm.py`, `config.py`, `.env.example`, `render.yaml` |

### OpenRouter Capabilities & Fallback Behavior
`OpenRouterService` exposes 7 methods, all guarded by `is_available()` (requires `openrouter_api_key`), a sliding-window rate limiter (`15 req/min`), input cap (`8000 chars`), `20s` timeout, immediate fallback on HTTP `401/403/404/408/413/429`, and Pydantic schema validation:
1. `generate_explanation()` -> Fallback: `template_explanation()`. Guarded by `_acceptable()` regex (`_FORBIDDEN`) and allergen-mention check.
2. `interpret_ocr_ingredients()` -> Fallback: `None` (Tesseract + deterministic normalizer).
3. `generate_staff_questions()` -> Fallback: deterministic `staff_questions()`.
4. `assist_recipe_draft()` -> Fallback: deterministic `normalize_ingredients()` + `kb.match()`.
5. `identify_product()` -> Fallback: `None` (barcode + OFF + name search).
6. `identify_restaurant_dish()` -> Fallback: `None` (fuzzy menu name matching).
7. `discover_public_recipe()` -> Uses `app.sources.web.search_provider()` (Brave Search if configured); returns `None` cleanly if unconfigured or no URLs found.

---

# 05 — End-to-End Workflows

Every major workflow is traced from the React frontend (`frontend/src/`) through FastAPI routes (`backend/app/api/routes/`), domain services/pipelines, and database persistence.

## 1. Packaged-Food Analysis Sequence (Photos / Barcode / Product Name)

```mermaid
sequenceDiagram
  actor C as Customer
  participant UI as PackagedCheckPage
  participant API as POST /api/analyze/packaged
  participant ORCH as orchestrate_packaged_processing
  participant BC as zxingcpp + OFFAdapter
  participant OCR as Tesseract OCR
  participant VIS as VisionProvider (OpenRouter/Local)
  participant ID as IdentityResolver
  participant ENG as Engine assess() + explain()
  participant DB as PostgreSQL

  C->>UI: Upload 1-3 photos / barcode / product name
  UI->>API: FormData + Idempotency-Key + JWT
  API->>API: Check _IDEMPOTENCY_CACHE + load_uploads (<=3, <=10MB, <=60MP)
  API->>ORCH: Launch async orchestration
  ORCH->>ORCH: SHA-256 deduplicate_loaded_images()
  par Barcode & OCR in ThreadPoolExecutor
    ORCH->>BC: scan_image_barcodes() (0°, 90°, 270°)
    ORCH->>OCR: run_ocr_with_provenance()
  end
  BC-->>ORCH: Physical barcodes (GTIN validated)
  ORCH->>BC: Progressive OpenFoodFactsAdapter.lookup() (cache + circuit breaker)
  BC-->>ORCH: OffProduct (or saved ProductSnapshot fallback)
  alt should_escalate_to_vision() is True
    ORCH->>VIS: identify_product() (advisory only)
    VIS-->>ORCH: ProductGuess
  end
  OCR-->>ORCH: MergedOcrEvidence (ingredients, Contains, May contain)
  ORCH->>ID: IdentityResolver.resolve() -> CONFIRMED|PROBABLE|AMBIGUOUS|UNIDENTIFIED
  API->>ENG: EvidenceAggregator -> analyze_for_user()
  ENG->>ENG: normalize -> NER -> KB graph -> fuse -> R1-R6 -> guarded explain()
  ENG->>DB: store_assessment() (no photos) + bg record_unresolved() + queue_flags_later()
  API-->>UI: PackagedAnalysisOut
```

### Key Workflow Details (Packaged, Text, Restaurant)
1. **Customer Registration & Allergy Profile (`SignupPage` -> `POST /api/auth/register/customer` -> `ProfilePage` -> `PUT /api/me/allergy-profile`)**:
   - Sign-up requires `allergy_profile` (`allergen_codes` and/or `custom_allergies`). Stored in `customer_allergies` and `customer_custom_allergies`. Updates also enqueue ingredient image discovery (`enqueue_discovery`) for custom terms.
2. **Packaged-Food Analysis (`PackagedCheckPage` -> `POST /api/analyze/packaged`)**:
   - Supports barcode, 1–3 photos, and/or product name. `Idempotency-Key` cached 300s.
   - `IdentityResolver` (`backend/app/packaged/identity.py`) enforces that **only `CONFIRMED` identity** authorizes product-specific DB evidence. AI vision barcode digits are never treated as physical barcodes.
3. **Manual Ingredient Text Analysis (`TextCheckPage` -> `POST /api/analyze/text`)**:
   - `LabelTextAdapter.convert()` creates a `label_text` `EvidenceSource` (`confidence=1.0`, `complete=True`), runs `analyze_for_user()`, stores `Assessment(kind="text")`.
4. **Registered Restaurant Dish Analysis (`RestaurantCheckPage` -> `POST /api/analyze/restaurant`)**:
   - Customer searches via `GET /api/public/restaurants` or `POST /api/public/restaurants/search` (Haversine ranking; customer coords never stored/logged).
   - `run_restaurant_pipeline()` (`backend/app/restaurant/pipeline.py`) matches `menu_item_id`, `dish_name` (`name_similarity`), or dish photo (`restaurant/vision.py`, capped at `PHOTO_ONLY_CAP = 0.6`).
   - Selects latest `RecipeVersion` with `effective_from <= now`. `verified` + fresh (`<= 365d`) supports absence (`restaurant_verified`); `unverified` (`restaurant_unverified`) only shows presence. Cross-contact records are attached separately.
5. **Unregistered Restaurant Dish Analysis (`RestaurantCheckPage` -> `POST /api/analyze/restaurant` with `restaurant_name`)**:
   - No `restaurant_id`. Optionally queries `public_recipe_candidates()` (`OpenRouterService.discover_public_recipe()` + Brave Search if configured). Passed as `public_recipe` (`UNKNOWN` at best). Always returns deterministic + optional AI `staff_questions()`.
6. **Restaurant Recipe Creation & Verification (`MenuPage` / `NewMenuItemPage` / `MenuItemPage` -> `POST /api/restaurants/{id}/menu`, `POST .../versions`, `POST .../verify`)**:
   - `EDITORS` (`owner`, `manager`) create immutable `RecipeVersion` snapshots. Optional `POST /api/restaurants/{id}/menu/ai-assist` drafts candidate ingredients via OpenRouter (or deterministic fallback) without auto-saving or verifying.
7. **Restaurant Feedback & Community Reports (2 Parallel Systems)**:
   - **Legacy/Direct Feedback (`FeedbackForm` / `MyFeedbackPage` -> `POST /api/feedback` -> `POST /api/restaurants/{id}/feedback/{id}/decision`)**: Staff can confirm (creates verified `RecipeVersion`), reject, or request clarification (`POST /api/me/feedback/{id}/clarification`).
   - **Community Intelligence Workflow A (`RestaurantFeedbackPage` -> `POST /api/community/reports`)**: 10-state lifecycle (`SUBMITTED` -> `UNDER_REVIEW` / `RESTAURANT_RESPONDED` / `CORRECTION_PROPOSED` -> `EXPERT_REVIEWED` -> `APPROVED` / `REJECTED` / `RESOLVED`), duplicate `submission_hash` guard, restaurant response (`POST /api/community/restaurant/reports/{id}/respond`), reviewer recommendation (`POST /api/reviewer/reports/{id}/recommend`), and admin moderation (`POST /api/community/admin/reports/{id}/moderate`).
8. **Community Knowledge Sharing — Workflow B (`CommunitySharePage` -> `POST /api/community/contributions`)**:
   - Customer shares packaged/restaurant/text/ingredient findings (`CommunityContribution`), others react (`confirm`/`dispute`/`outdated` via `POST .../react`), reviewers recommend (`POST /api/reviewer/contributions/{id}/recommend`), admins moderate (`POST /api/community/admin/contributions/{id}/moderate`). Never automatically becomes authoritative engine truth.
9. **Knowledge Proposal & Four-Eyes Approval (`KnowledgePage` -> `POST /api/knowledge/proposals` -> `POST /api/reviewer/proposals/{id}/recommend` -> `POST /api/knowledge/proposals/{id}/decision`)**:
   - Admin proposes concept/alias/relation/FoodOn mapping/regulatory entry. Reviewer (cannot be proposer) recommends. Second admin approves -> `workflow.decide()` runs `validate_kb()` + `kb_regression.py` + safety benchmark; if any fail, proposal is rejected and **not** published. Passing creates a new `KnowledgeVersion` and `KnowledgeChange`.
10. **Allergy Passport & Unicode PDF (`AllergyPassportPage` -> `GET/PUT /api/indian/passport`, `GET /api/indian/passport/pdf`, `POST /api/indian/passport/share`, `GET /api/public/passport/{raw_token}`)**:
    - Generates A4 PDF in `en`, `mr`, or `hi` using `fpdf2` (`services/passport_pdf.py`) with system Unicode/Devanagari fonts (`Nirmala.ttf`, `NotoSansDevanagari`, `Lohit-Devanagari`, `DejaVuSans`). Share tokens are SHA-256 hashed (`PassportShareToken`), revocable, and time-limited.
11. **Ingredient Image Discovery (`IngredientImage.tsx` -> `GET /api/ingredient-images/lookup`, `POST /api/ingredient-images/batch`)**:
    - Checks `ingredient_images` DB cache -> enqueues background discovery (`OpenverseProvider`, `WikimediaProvider`) -> validates license & relevance score (`>= 45.0`), re-encodes to WebP in `storage/ingredient_images/` -> falls back to deterministic botanical SVG sticker (`/api/ingredient-images/fallback/{category}`).
12. **Assessment History & Outdated Detection (`HistoryPage` -> `GET /api/me/assessments`)**:
    - `_outdated()` checks if `knowledge_version`, `recipe_version_id`, or `product_snapshot_id` has been superseded since the assessment was saved.
13. **Real-Time Notifications (`SyncProvider` -> `WS /api/ws?token=...` + `GET /api/community/notifications`)**:
    - Transactional `DomainEvent` records are committed in PostgreSQL and broadcast via `ConnectionManager.broadcast_event()` to authorized rooms (`user:{id}`, `restaurant:{id}`, `role:admin`, `public:*`).
14. **Administrative Monitoring (`MonitoringPage`, `TracesPage`, `SourcesPage`, `AdminAuditPage`)**:
    - Aggregates `Assessment.trace` latencies, rule counts, `adapter_health()`, `background_stats()`, `image_job_stats()`, `process_stats()`, and `AuditRecord` logs without exposing PII or allergy profiles.

---

# 06 — API Reference (Verified Route Inventory)

All **142 registered endpoints** (141 HTTP + 1 WebSocket) from `backend/app/main.py` and `backend/app/api/routes/*.py`, mounted under `/api`.

## 1. Health, Auth & Customer Account
| Method | Full Route | Auth / Role | Purpose | Source |
|---|---|---|---|---|
| `GET` | `/api/health` | Public | DB `SELECT 1` health + `demo_mode` flag | `main.py:80` |
| `POST` | `/api/auth/register/customer` | Public | Register customer + required allergy profile | `auth.py:24` |
| `POST` | `/api/auth/register/restaurant` | Public | Register restaurant owner + restaurant + branch | `auth.py:43` |
| `POST` | `/api/auth/login` | Public | JWT login (5-failure lockout, HTTP 429) | `auth.py:54` |
| `GET` | `/api/auth/me` | `CurrentUser` | Current user info | `auth.py:72` |
| `GET` | `/api/me/allergy-profile` | `CurrentCustomer` | Get saved allergens & custom terms | `profile.py:11` |
| `PUT` | `/api/me/allergy-profile` | `CurrentCustomer` | Update allergies + enqueue image discovery | `profile.py:16` |
| `GET` | `/api/allergens` | Public | List 15 allergens (`?jurisdiction=EU\|US\|IN`) | `allergens.py:12` |
| `GET` | `/api/me/export` | `CurrentCustomer` | Export account, profile, assessments, feedback | `account.py:17` |
| `DELETE` | `/api/me` | `CurrentCustomer` | Delete account (requires password) | `account.py:37` |

## 2. Core Analysis & History
| Method | Full Route | Auth / Role | Purpose | Source |
|---|---|---|---|---|
| `POST` | `/api/analyze/text` | `CurrentCustomer` | Analyze typed ingredient & may-contain text | `analyze.py:21` |
| `POST` | `/api/analyze/packaged` | `CurrentCustomer` | Parallel packaged-food analysis (<=3 photos, barcode, name, `Idempotency-Key`) | `packaged.py:51` |
| `POST` | `/api/analyze/restaurant` | `CurrentCustomer` | Registered or unregistered restaurant dish check | `restaurant_analysis.py:12` |
| `GET` | `/api/me/assessments` | `CurrentCustomer` | List saved assessments with `outdated` check | `history.py:70` |
| `GET` | `/api/me/assessments/count` | `CurrentCustomer` | Count customer's assessments | `history.py:80` |
| `GET` | `/api/me/assessments/{assessment_id}` | `CurrentCustomer` | Full assessment detail & sources | `history.py:85` |
| `DELETE` | `/api/me/assessments/{assessment_id}` | `CurrentCustomer` | Delete saved assessment | `history.py:93` |

## 3. Public Restaurant Directory & Legacy Feedback
| Method | Full Route | Auth / Role | Purpose | Source |
|---|---|---|---|---|
| `GET` | `/api/public/restaurants` | `CurrentUser` | Search active restaurants & branches (no recipes) | `public.py:41` |
| `POST` | `/api/public/restaurants/search` | `CurrentUser` | Nearby Haversine search (coords in body, not logged) | `public.py:68` |
| `GET` | `/api/public/restaurants/{restaurant_id}/branches/{branch_id}/menu` | `CurrentUser` | Public branch menu item names/categories | `public.py:102` |
| `POST` | `/api/feedback` | `CurrentCustomer` | Submit dish correction suggestion | `feedback.py:12` |
| `GET` | `/api/me/feedback` | `CurrentCustomer` | List customer's submitted suggestions | `feedback.py:20` |
| `POST` | `/api/me/feedback/{feedback_id}/clarification` | `CurrentCustomer` | Reply to staff clarification question | `feedback.py:26` |

## 4. Restaurant Dashboard (`/api/restaurants/{restaurant_id}/*`, Tenant-Isolated)
All routes enforce `RestaurantAccess` (`ANY_MEMBER` = staff/manager/owner, `EDITORS` = manager/owner, `OWNERS` = owner). Non-members receive `404`.
- `GET /api/restaurants/{restaurant_id}` (`ANY_MEMBER`): Dashboard stats (`restaurants.py:110`)
- `PATCH /api/restaurants/{restaurant_id}` (`OWNERS`): Update restaurant details (`restaurants.py:135`)
- `GET /branches` (`ANY_MEMBER`), `POST /branches` (`OWNERS`), `PATCH /branches/{branch_id}` (`OWNERS`) (`restaurants.py:149-164`)
- `GET /team` (`ANY_MEMBER`), `POST /team` (`OWNERS`), `PATCH /team/{user_id}` (`OWNERS`), `DELETE /team/{user_id}` (`OWNERS`) (`restaurants.py:193-240`)
- `GET /menu` (`ANY_MEMBER`), `POST /menu` (`EDITORS`), `GET /menu/{item_id}` (`ANY_MEMBER`), `PATCH /menu/{item_id}` (`EDITORS`), `DELETE /menu/{item_id}` (`EDITORS`) (`restaurants.py:253-305`)
- `POST /menu/{item_id}/versions` (`EDITORS`), `POST /menu/{item_id}/versions/{version_id}/verify` (`EDITORS`) (`restaurants.py:314-327`)
- `POST /menu/ai-assist` (`EDITORS`): OpenRouter / deterministic recipe draft helper (`restaurants.py:351`)
- `POST /ingredients/check` (`ANY_MEMBER`): Suggest allergen codes for ingredient names (`restaurants.py:388`)
- `GET /feedback` (`ANY_MEMBER`), `POST /feedback/{feedback_id}/decision` (`EDITORS`) (`restaurants.py:402-414`)
- `GET /review-queue` (`ANY_MEMBER`), `POST /review-queue/{item_id}/decision` (`EDITORS`) (`review.py:105-116`)
- `GET /audit` (`EDITORS`): Restaurant audit log (`restaurants.py:427`)

## 5. Knowledge Base, Review Queue, Reviewer & Admin
- **Knowledge (`knowledge.py`)**:
  - `GET /api/knowledge/decision-matrix` (**Public**): Engine policy, rules, thresholds (`knowledge.py:45`)
  - `POST /api/knowledge/resolve` (`CurrentUser`): Stage-by-stage ingredient resolution (`knowledge.py:51`)
  - `GET /api/knowledge/regulatory` (`CurrentUser`): EU, US, IN regulatory lists (`knowledge.py:60`)
  - `GET /api/knowledge/summary`, `GET /concepts`, `GET /concepts/{slug}`, `GET /changes` (`CurrentAdmin`) (`knowledge.py:73-140`)
  - `POST /api/knowledge/proposals` (`CurrentAdmin`), `GET /proposals` (`CurrentReviewer`), `POST /proposals/{id}/decision` (`CurrentAdmin`) (`knowledge.py:169-184`)
  - `GET /api/knowledge/unresolved` (`CurrentReviewer`), `POST /unresolved/{id}` (`CurrentAdmin`) (`knowledge.py:203-213`)
- **Review & Sources (`review.py`)**:
  - `GET /api/review-queue`, `GET /api/review-queue/summary`, `POST /api/review-queue/{id}/decision` (`CurrentAdmin`) (`review.py:63-89`)
  - `GET /api/sources` (`CurrentAdmin`): Adapter health counters (`review.py:131`)
- **Reviewer & User Role Admin (`reviewer.py`)**:
  - `GET /api/reviewer/tasks` (`CurrentReviewer`: allows `reviewer` or `admin`) (`reviewer.py:39`)
  - `POST /api/reviewer/proposals/{id}/recommend`, `POST /api/reviewer/reports/{id}/recommend`, `POST /api/reviewer/contributions/{id}/recommend` (`CurrentReviewer`) (`reviewer.py:151-265`)
  - `GET /api/admin/users`, `PATCH /api/admin/users/{id}/role` (`CurrentAdmin`) (`reviewer.py:330-339`)
- **Admin Monitoring & Sites (`admin.py`)**:
  - `GET /api/admin/metrics`, `GET /api/admin/assessments`, `GET /api/admin/assessments/{id}`, `GET /api/admin/audit` (`CurrentAdmin`) (`admin.py:40-186`)
  - `GET /api/admin/manufacturer-sites`, `POST /api/admin/manufacturer-sites`, `DELETE /api/admin/manufacturer-sites/{id}` (`CurrentAdmin`) (`admin.py:209-232`)

## 6. Indian Platform (`indian_platform.py` — 25 endpoints)
- Public/Open: `GET /api/indian/ingredients`, `GET /api/indian/ingredients/{slug}`, `GET /api/indian/regions`, `GET /api/indian/dishes`, `GET /api/indian/dishes/{slug}`, `GET /api/indian/awareness`, `GET /api/indian/search`, `GET /api/public/passport/{raw_token}`.
- Authenticated (`CurrentUser` / `CurrentCustomer`): `POST /api/indian/hidden-detector`, `POST /api/indian/restaurant-questions`, `POST /GET /DELETE /api/indian/comparisons`, `GET /api/indian/learning/modules`, `POST /api/indian/learning/progress`, `GET/PUT /api/indian/passport`, `GET /api/indian/passport/pdf`, `POST/DELETE /api/indian/passport/share`, `GET /api/indian/history-insights`, `POST /api/indian/corrections`, `GET /api/indian/corrections/mine`.
- Admin (`CurrentAdmin`): `GET /api/admin/indian/corrections`, `POST /api/admin/indian/corrections/{id}/decision`, `POST /api/admin/indian/ingredients`.

## 7. Community Intelligence, Workflow B & Ingredient Images
- **Community (`community.py` — 24 HTTP + 1 WS)**:
  - `WS /api/ws` (JWT query param), `GET /api/community/restaurants/{rid}/dishes/{mid}/insights`, `GET /api/community/discovery`
  - Follows: `GET /api/community/follows`, `POST/DELETE /api/community/follows/restaurants/{rid}`, `POST/DELETE /api/community/follows/dishes/{mid}`
  - Reports (Workflow A): `POST /api/community/reports`, `GET /api/community/reports/mine`, `GET /api/community/restaurant/reports`, `POST /api/community/restaurant/reports/{id}/respond`, `PUT /api/community/restaurant/menu/{mid}/declaration`, `GET /api/community/restaurant/menu/{mid}/history`, `GET /api/community/restaurant/analytics`
  - Admin Moderation: `GET /api/community/admin/reports`, `POST /api/community/admin/reports/{id}/moderate`, `PUT /api/community/admin/restaurants/{rid}/menu/{mid}/declaration`, `GET /api/community/admin/audit`
  - Notifications: `GET /api/community/notifications`, `GET .../unread-count`, `POST .../{id}/read`, `POST .../read-all`, `GET/PUT .../preferences`
- **Community Sharing (`community_sharing.py` — 8 endpoints)**:
  - `POST /api/community/contributions`, `GET .../mine`, `GET .../match`, `GET .../{id}`, `PATCH .../{id}`, `POST .../{id}/withdraw`, `POST .../{id}/react`, `POST /api/community/admin/contributions/{id}/moderate`
- **Ingredient Images (`ingredient_images.py` — 8 endpoints)**:
  - Public/Cached: `GET /api/ingredient-images/fallback/{category}`, `GET /api/ingredient-images/file/{image_id}`, `GET /api/ingredient-images/lookup`, `POST /api/ingredient-images/batch`
  - Admin: `GET /api/admin/ingredient-images`, `POST .../rediscover`, `POST .../upload`, `DELETE .../{image_id}`

---

# 07 — Database and Knowledge Model

## 1. Schema Overview
- **Database Engine:** PostgreSQL 16 (`psycopg[binary] 3.3.6`, SQLAlchemy `2.1.6`)
- **Total Tables:** **48** SQLAlchemy models across 8 files in `backend/app/models/`.
- **Migrations:** **8** Alembic revisions in `backend/migrations/versions/` (`0001` through `0008`), applied transactionally at startup via `app.db.migrate.migrate(engine)`. Older pre-Alembic databases are safely adopted (`0001` baseline stamp if tables exist).

### Alembic Migration History
| Revision | File | Scope |
|---|---|---|
| `0001` | `0001_baseline_schema.py` | Core users, allergens, restaurants, recipes, knowledge, evidence, feedback, review |
| `0002` | `0002_assessment_kind_index.py` | Index `ix_assessments_kind_created_at` |
| `0003` | `0003_branch_coordinates.py` | `branches.latitude`, `branches.longitude` |
| `0004` | `0004_indian_allergen_platform.py` | 8 Indian platform tables (`indian_ingredients`, `indian_dishes`, `product_comparisons`, `learning_progress`, `allergy_passports`, `passport_share_tokens`, `community_corrections`, `allergen_awareness_cards`) |
| `0005` | `0005_community_intelligence.py` | Community reports, responses, moderation, notifications, follows, domain events, `RecipeVersion`/`AuditRecord` extensions |
| `0006` | `0006_ingredient_images.py` | `ingredient_images` table |
| `0007` | `0007_role_separation_and_community_sharing.py` | `reviewer` role enum, reviewer recommendation columns, `community_contributions`, `community_confirmations` |
| `0008` | `0008_sync_indexes.py` | Syncs remaining indexes with SQLAlchemy models |

## 2. Entity-Relationship Diagram (Core & Domain Groups)

```mermaid
erDiagram
  users ||--o{ customer_allergies : declares
  users ||--o{ customer_custom_allergies : declares
  users ||--o{ restaurant_memberships : belongs_to
  users ||--o{ assessments : runs
  users ||--o| allergy_passports : owns
  allergy_passports ||--o{ passport_share_tokens : shares

  allergens ||--o{ allergen_terms : has_synonyms_exclusions
  allergens ||--o{ customer_allergies : referenced_by
  allergens ||--o{ allergen_hierarchy : child_parent
  allergens ||--o{ regulatory_entries : listed_in
  regulatory_lists ||--o{ regulatory_entries : contains

  restaurants ||--o{ restaurant_memberships : has_staff
  restaurants ||--o{ branches : operates
  branches ||--o{ menu_items : serves
  menu_items ||--o{ recipe_versions : versioned_by
  recipe_versions ||--o{ ingredient_records : lists
  recipe_versions ||--o{ allergen_records : declares
  recipe_versions ||--o{ cross_contact_records : warns

  ingredient_concepts ||--o{ concept_aliases : named_by
  ingredient_concepts ||--o{ concept_relations : subject_object
  ingredient_concepts ||--o{ unresolved_ingredients : resolves
  knowledge_proposals ||--o{ knowledge_changes : produces

  product_snapshots ||--o{ assessments : linked_to
  recipe_versions ||--o{ assessments : linked_to

  community_reports ||--o{ restaurant_report_responses : answered_by
  community_reports ||--o{ moderation_decisions : moderated_by
  community_contributions ||--o{ community_confirmations : reacted_by
```

## 3. Complete Table Inventory (48 Tables)
1. **Identity & Allergies (5):** `users`, `customer_allergies`, `customer_custom_allergies`, `allergens`, `allergen_terms`.
2. **Restaurants & Recipes (8):** `restaurants`, `restaurant_memberships`, `branches`, `menu_items`, `recipe_versions`, `ingredient_records`, `allergen_records`, `cross_contact_records`.
3. **Knowledge Layer & Governance (10):** `knowledge_versions`, `ingredient_concepts`, `concept_aliases`, `concept_relations`, `allergen_hierarchy`, `regulatory_lists`, `regulatory_entries`, `knowledge_proposals`, `knowledge_changes`, `unresolved_ingredients`.
4. **Evidence, Assessments & Monitoring (6):** `product_snapshots`, `assessments`, `manufacturer_sites`, `feedback_suggestions`, `audit_records`, `review_items`.
5. **Indian Platform (8):** `indian_ingredients`, `indian_dishes`, `product_comparisons`, `learning_progress`, `allergy_passports`, `passport_share_tokens`, `community_corrections`, `allergen_awareness_cards`.
6. **Community Intelligence & Realtime (10):** `community_reports`, `restaurant_report_responses`, `moderation_decisions`, `notifications`, `notification_preferences`, `user_restaurant_follows`, `user_dish_follows`, `domain_events`, `community_contributions`, `community_confirmations`.
7. **Ingredient Images (1):** `ingredient_images`.

## 4. Seeded Knowledge Base Counts (Verified from `backend/app/seed/`)
- **Allergens (`allergen_data.py`):** **15** (14 EU FIC Annex II + `wheat` as US-distinct child of `gluten`).
- **Ingredient Concepts (`concept_data.py`):** **228** concepts across 8 `ConceptType`s (`food_source`, `ingredient`, `derivative`, `protein`, `allergen_substance`, `additive`, `prepared_food`, `general_term`).
- **Concept Relations (`concept_data.py`):** **174** directed typed relations.
- **FoodOn Mappings (`foodon_mappings.json`):** **93** verified mappings (FoodOn commit `cd73540`, `2026-09-20`), **3** excluded false-matches (e.g., `kiwi` bird), **24** alias-only review candidates.
- **Spelling Variants (`spelling_data.py`):** **74** reviewed regional/misspelling pairs.
- **Indian Platform (`indian_seed.py`, `learning_data.py`):** **28** Indian ingredients, **31** regional Indian dishes, **15** allergen awareness cards, **10** learning modules.
- **Regulatory Lists (`regulatory_data.py`):** `EU` (1169/2011 Annex II, `curated`), `US` (FALCPA/FASTER, `curated`), `IN` (FSSAI Labelling & Display Regulations 2020, **`unverified`**).

---

# 08 — Frontend and Role Workflows

## 1. Frontend Architecture (`frontend/src/`)
- **Stack:** React `19.3.1`, TypeScript `5.9.3`, React Router `7.18.5`, Vite `7.3.7`.
- **Entry & Shell:** `main.tsx` -> `App.tsx` (`AuthProvider`, `I18nProvider`, `SyncProvider` inside `RequireRole`).
- **API Client (`api/client.ts`):** Reads JWT from `localStorage` (`allergyguard.token`), prepends `VITE_API_BASE_URL` + `/api`, dispatches `allergyguard:logout` on HTTP `401`.
- **Realtime (`api/sync.tsx`):** Connects WebSocket to `/api/ws?token=...`, manages unread notifications, room subscriptions, and event deduplication.
- **Multilingual UI (`i18n/`):** `en.ts`, `mr.ts` (Marathi), `hi.ts` (Hindi), plus `locField()` helper for multilingual backend objects.

## 2. Role-Based Route Map (`frontend/src/App.tsx`)

### Guest Routes (`<GuestOnly />` + Public)
- `/login` (`LoginPage`), `/signup` (`SignupPage`), `/signup/restaurant` (`RestaurantSignupPage`)
- `/passport/shared/:token` (`SharedPassportViewPage` — public revocable passport view)

### Customer Routes (`<RequireRole role="customer" />` — 23 routes)
- Core Checks: `/` (`HomePage`), `/check/packaged` (`PackagedCheckPage`), `/check/restaurant` (`RestaurantCheckPage`), `/check/text` (`TextCheckPage`)
- Profile & History: `/profile` (`ProfilePage`), `/history` (`HistoryPage`), `/history/:id` (`HistoryDetailPage`), `/feedback` (`MyFeedbackPage`), `/guide` (`FoodLabelGuidePage`)
- Community: `/community` (`CustomerCommunityPage`), `/community/restaurant-feedback` (`RestaurantFeedbackPage`), `/community/reports/:reportId` (`ReportDetailPage`), `/community/share` (`CommunitySharePage`), `/community/share/:contributionId` (`ContributionDetailPage`)
- Indian Platform & Tools: `/explore/ingredients` (`ExploreIngredientsPage`), `/explore/ingredients/:slug` (`IngredientDetailPage`), `/explore/dishes` (`ExploreDishesPage`), `/explore/dishes/:slug` (`DishDetailPage`), `/tools/hidden-detector` (`HiddenDetectorPage`), `/tools/questions` (`RestaurantQuestionsPage`), `/tools/compare` (`CompareProductsPage`), `/learn` (`LearningModePage`), `/awareness` (`AwarenessCardsPage`), `/corrections` (`CorrectionsPage`), `/passport` (`AllergyPassportPage`)

### Restaurant Routes (`<RequireRole role="restaurant" />` — 11 nested routes under `/dashboard`)
- `/dashboard` (`OverviewPage`), `/dashboard/menu` (`MenuPage`), `/dashboard/menu/new` (`NewMenuItemPage`), `/dashboard/menu/:itemId` (`MenuItemPage` + `RecipeEditor.tsx`), `/dashboard/feedback` (`FeedbackPage`), `/dashboard/review` (`ReviewPage`), `/dashboard/branches` (`BranchesPage`), `/dashboard/team` (`TeamPage`), `/dashboard/settings` (`SettingsPage`), `/dashboard/audit` (`AuditPage`), `/dashboard/community` (`RestaurantCommunityPage`)

### Reviewer Routes (`<RequireRole role="reviewer" />` — 1 route)
- `/reviewer` (`ReviewerDashboardPage` — tabs for proposals, community reports, community findings, uncertain matches)

### Admin Routes (`<RequireRole role="admin" />` — 10 nested routes under `/admin`)
- `/admin` (`MonitoringPage`), `/admin/review` (`AdminReviewPage`), `/admin/knowledge` (`KnowledgePage`), `/admin/unresolved` (`UnresolvedPage`), `/admin/sources` (`SourcesPage`), `/admin/manufacturers` (`ManufacturerSitesPage`), `/admin/traces` (`TracesPage`), `/admin/audit` (`AdminAuditPage`), `/admin/indian` (`IndianAdminPage`), `/admin/community` (`AdminCommunityPage`)

## 3. Notable Frontend UX & Safety Features
- **Short Answer First (`ResultView.tsx`):** Displays an at-a-glance outcome summary per user allergen before detailed evidence chains, FoodOn IDs, and conflicts.
- **Upload Guardrails (`PhotoPicker.tsx` / `PackagedCheck.tsx`):** Prevents duplicate file selection, generates `Idempotency-Key` headers, shows per-photo quality notes, `targeted_requests`, and `alert_level`.
- **Accessibility & Responsive Design:** Skip link (`#main-content`), collapsible desktop sidebar + mobile drawer (`app-sidebar`), keyboard `Escape` handling, and ARIA attributes.
- **Demo Environment Banner (`TopBar`):** Polls `GET /api/health` and displays `DEMO ENVIRONMENT · Sample data` when `demo_mode` is true.

---

# 09 — Food-Allergy Safety and Security Audit

## 1. Allergen Decision Rules & Outcomes (`backend/app/engine/assess.py`, `rules.py`)
Every allergen in a user's profile (plus `other_allergens` found) receives one of four outcomes, evaluated in strict first-match order:

1. **`PRESENT` (`R1.present_ingredient`, `R1.present_declared`)**: Presence or declared allergen in an authoritative source (`label_text`, `label_ocr` with confidence >= `0.6`, `product_db` / `manufacturer` / `restaurant_verified` / `restaurant_unverified` with identity confidence >= `0.7`). Note: `fuzzy` and `semantic` matches produce `kind="candidate"`, never `"presence"`, so they cannot trigger `PRESENT` alone (`assess.py:231`).
2. **`POSSIBLE_CROSS_CONTACT` (`R2.cross_contact_declared`, `R2.cross_contact_candidate`)**: Any cross-contact record or precautionary statement (`"may contain..."`, `"made in a factory..."`).
3. **`UNKNOWN` (`R3.unverified_candidate`, `R3.possible_source`, `R4.free_from_claim`)**:
   - `R3`: Candidate evidence from unverified sources (`public_recipe`, `customer_suggestion`, `web_page`), low-confidence identity, `fuzzy`/`semantic` match, or `possible` concept relationship (e.g., `lecithin`, `vegetable oil`).
   - `R4`: Only a `"free-from"` claim mentions the allergen (never accepted as proof of absence).
4. **`NOT_LISTED_IN_VERIFIED_RECORDS` (`R5.not_listed_verified`)**: Reachable **only** when `absence_supported` is True — requiring >= 1 `ABSENCE_CAPABLE` source (`label_text`, `label_ocr`, `product_db`, `manufacturer`, `restaurant_verified`) that is identified (`>= 0.7`), complete, readable (`>= 0.6`), non-empty, fresh (`<= 365d` restaurant / `<= 1095d` product), has zero unresolved/incomplete ingredients, and has no unresolved `ingredient_difference` conflict.
5. **`UNKNOWN` (`R6.absence_not_supported`)**: Default fallback with blocker (`B.no_eligible_source` or `B.list_mismatch`).

**Never Safe:** No code path returns `"safe"` or guarantees allergen absence.

## 2. LLM & AI Safety Boundaries
- **Cannot alter outcomes, evidence, confidence, or records:** `OpenRouterService` (`backend/app/core/llm.py`) is never called inside `assess()` or `_decide()`.
- **Explanation Guardrail (`backend/app/engine/explain.py`):** `_acceptable()` rejects any LLM explanation matching `_FORBIDDEN` (e.g., `"safe to eat"`, `"allergen-free"`, `"no risk"`, `"harmless"`, `"proven absent"`, `"guarantee"`) or omitting any user allergen or contradicting its outcome (`_clause_matches_outcome()`), falling back to `template_explanation()`.
- **Vision Guardrail (`packaged/identity.py:147`):** AI-suggested `barcode_digits` are explicitly ignored as physical barcodes; only `CONFIRMED` identity authorizes product-specific DB evidence.
- **Prompt Injection Defense (`sources/web.py:8`):** Web/manufacturer page HTML is parsed deterministically without passing raw HTML to an LLM.

## 3. Security, Privacy & Authorization Controls
- **Passwords & JWT (`core/security.py`):** `bcrypt` password hashing; HS256 JWTs requiring `exp` and `sub` (`alg: none` rejected). **Limitation:** No token revocation list; tokens remain valid until expiry (`JWT_EXPIRE_MINUTES=1440`).
- **RBAC & Tenant Isolation (`api/deps.py`):**
  - `CurrentCustomer` blocks `restaurant`, `reviewer`, `admin`.
  - `CurrentReviewer` allows `reviewer` and `admin`.
  - `CurrentAdmin` blocks `customer`, `restaurant`, `reviewer`.
  - `RestaurantAccess` (`ANY_MEMBER`, `EDITORS`, `OWNERS`) returns `404` for non-members to prevent restaurant ID enumeration.
- **Privacy & PII (`observability.py`, `core/geo.py`):**
  - Photos are processed in memory and **never** persisted.
  - Customer GPS coordinates travel in `POST /api/public/restaurants/search` body only, are never stored or logged.
  - Structured logs omit names, emails, allergy profiles, and ingredient text.
- **Upload Hardening (`packaged/images.py`, `routes/packaged.py`):** Max 3 photos, `10 MB` per file, `25 MB` total, JPEG/PNG/WebP only, `MAX_PIXELS = 60_000_000` decompression-bomb check before decoding.
- **Security Headers (`observability.py`):** `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`.
- **Single-Process Limitations:** Login throttling (`5` failures -> `15 min` lockout), photo-job semaphores, and WebSocket rooms are per-process memory (not shared across multiple workers).
- **Important Distinction:** Software safety tests (`test_locked_safety_spec.py`, `52/52` release gate) verify **software rule adherence**, NOT clinical efficacy or real-world food safety.

---

# 10 — Research and Evaluation Audit

## 1. Research Problem & Methodology
- **Problem:** Consumer food-allergy tools using naive keyword matching miss hidden derivatives (e.g., *sodium caseinate* -> milk), fail on OCR noise, and dangerously conflate "no match found" with "allergen absent".
- **Implemented Methodology:** Multi-stage ingredient normalization + ontology/FoodOn graph traversal + source-reliability/freshness/conflict fusion + 6-rule asymmetric decision engine (`R1–R6`).
- **Ablation Framework (`backend/app/engine/ablation.py`):** Context-variable switches (`no_ontology`, `no_normalization`, `no_compound`, `no_source_reliability`, `no_conflicts`, `no_uncertainty`) isolated from production requests.

## 2. Evaluation Datasets (`backend/app/evaluation/`)
- **Development Set (9 JSON datasets, 372 cases, 401 checks):** `normalization` (43), `ocr_correction` (25), `synonyms` (49), `ontology` (52), `reasoning` (89), `compound` (12), `fusion` (17 cases / 21 checks), `uncertainty` (20 cases / 24 checks), `safety` (65 cases / 86 checks). Used for CI regression gating (`52/52` checks in `release_criteria.json`).
- **Held-Out Test Set (3 JSON datasets, 121 cases, 169 checks):** Frozen on `2026-10-31` via SHA-256 `MANIFEST.json`: `ingredients` (65 cases / 81 checks), `ocr` (16 cases / 19 checks), `scenarios` (40 cases / 69 checks). Verified intact by `test_heldout_frozen.py` during this audit.

## 3. Historical Held-Out Experiment Results (`docs/experiments/2026-10-31-final/`)
*Recorded on `2026-10-31` at commit `41dc8e4`, KB SHA-256 `86cbd298d055`, Tesseract `5.3.4` (not re-run during this audit to preserve held-out integrity and because Tesseract is absent locally).*

| Method | Accuracy | Precision | Recall (95% CI) | F1 | False Negatives | False Positives | Unknown Share | Exact Outcome |
|---|---|---|---|---|---|---|---|---|
| **AllergyGuard (Proposed)** | **0.957** | 0.946 | **1.000** (0.932–1.000) | **0.973** | **0** | 3 | 30.4% | **0.913** |
| **B3 Knowledge Mapping** | 0.783 | 1.000 | 0.717 (0.58–0.82) | 0.835 | 15 | 0 | 0.0% | 0.754 |
| **B2 Synonym Matching** | 0.754 | 1.000 | 0.679 (0.55–0.79) | 0.809 | 17 | 0 | 0.0% | 0.725 |
| **B1 Exact Matching** | 0.493 | 0.950 | 0.358 (0.24–0.49) | 0.520 | 34 | 1 | 0.0% | 0.478 |

- **McNemar Exact Tests (53 positives):** AllergyGuard vs B1 (`34:0`, $p = 1.2 \times 10^{-10}$), vs B2 (`17:0`, $p = 1.5 \times 10^{-5}$), vs B3 (`15:0`, $p = 6.1 \times 10^{-5}$).
- **Ingredient-Level Link Recall / False-Link Rate:**
  - `ingredients` (65 cases): Proposed `0.983 / 0.045`, B3 `0.983 / 0.045`, B2 `0.983 / 0.045`, B1 `0.373 / 0.045`.
  - `ocr` (16 cases): Proposed `0.929 / 0.400`, B3 `0.286 / 0.000`, B2 `0.071 / 0.000`, B1 `0.000 / 0.000`.
- **Ablation Key Finding:** Switching off `uncertainty` caused **10 false negatives** (recall dropped `1.000 -> 0.811`); `source_reliability` off caused **3 FN**; `ontology` off caused **2 FN**.
- **Synthetic OCR (`docs/ocr-evaluation-generated.md`):** 25 generated images (`clean`, `blur`, `jpeg`, `low_light`, `rotated`): mean CER `0.000`, WER `0.000`, recall `1.000`.

## 4. Critical Research & Validation Limitations
1. **Author-Created Datasets:** Both development and held-out datasets were written by the project developer; `docs/expert-review-sheet.csv` (255 rows) has **not** yet received independent clinical/domain expert verdicts.
2. **Small Held-Out Sample Size:** 69 scenario checks yield a 95% CI of `0.932–1.000` for recall (cannot statistically rule out miss rates below ~7%).
3. **No Real-World Photo Benchmark Yet:** `docs/OCR_REAL_WORLD_EVALUATION.md` explicitly states real-world OCR has **not** been measured on >= 50 real package photos.
4. **No Clinical or Human-Comprehension Study:** No user study has verified whether allergy patients correctly interpret `NOT_LISTED_IN_VERIFIED_RECORDS` vs `UNKNOWN`.
5. **Post-Held-Out KB Updates:** Commit `a7a4061` added KB fixes after the `41dc8e4` held-out run (`203` -> `209` concepts); the frozen held-out set cannot be used to claim post-fix generalization without a new held-out set.

---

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

---

# 12 — Implementation Gaps and Roadmap

## 1. Gap Classification Summary
Gaps are classified strictly from verified code, tests, and documentation:
- **Partially Implemented:** Core exists, but scope/verification/edge cases are incomplete.
- **Configuration-Dependent:** Implemented cleanly, requires external API keys, binaries, or services.
- **Verification Gaps:** Code exists, but lacks real-world/clinical/runtime verification.
- **Documented but Not Implemented / Deprecated:** Historical claims not present or replaced.
- **Newly Recommended Improvements:** Engineering/safety enhancements identified during this audit.

## 2. Prioritized Gap Register

| Gap ID | Feature ID | Name | Category | Priority | Missing / Limitation | Relevant Files | Acceptance Criteria |
|---|---|---|---|---|---|---|---|
| `GAP-001` | `AG-OCR-002` | Real-World Label Photo OCR Validation | Verification Gap | **P1** | Only 25 synthetic images tested (`CER 0.0`); >=50 real package photos not yet collected/evaluated. | `backend/app/evaluation/ocr_eval.py`, `docs/OCR_REAL_WORLD_EVALUATION.md` | Collect >=50 transcribed real label photos and run `ocr_eval.py` with documented CER/WER/allergen recall. |
| `GAP-002` | `AG-RES-002` | Independent Expert Review of Benchmark Labels | Verification Gap | **P1** | `docs/expert-review-sheet.csv` (255 rows) has empty verdict columns; all labels are author-written. | `docs/expert-review-sheet.csv`, `backend/app/evaluation/expert_review.py` | Qualified nutrition/allergy expert completes verdicts; disagreements reconciled in a versioned dataset. |
| `GAP-003` | `AG-KB-004` | India FSSAI Regulatory List Verification | Partially Implemented | **P1** | `IN` regulatory list is seeded with `status=unverified` because official FSSAI text was not retrieved. | `backend/app/seed/regulatory_data.py`, `backend/app/api/routes/knowledge.py` | Verify `IN` entries against official FSSAI Labelling & Display Regulations 2020 and promote status to `curated`/`verified`. |
| `GAP-004` | `AG-LLM-001`..`007` | OpenRouter LLM, Vision & Brave Search Live Verification | Configuration-Dependent | **P1** | All 7 OpenRouter methods & Brave search are mock-tested only; live API behavior unverified without keys. | `backend/app/core/llm.py`, `backend/app/sources/web.py` | Smoke-test live OpenRouter (`openrouter/free` + vision model) and Brave Search with valid keys; record latency/parse success. |
| `GAP-005` | `AG-INF-001` | Shared Multi-Worker State (Redis / PubSub) | Partially Implemented | **P1** | Login throttle, photo semaphores, TTLCaches, circuit breakers, and WS `ConnectionManager` are single-process in-memory. | `core/throttle.py`, `core/limits.py`, `core/cache.py`, `sources/base.py`, `realtime/manager.py` | Back shared limits/caches/WS broadcast with Redis when `workers > 1`. |
| `GAP-006` | `AG-SEC-002` | JWT Token Revocation on Logout / Password Change | Partially Implemented | **P2** | Stateless HS256 JWTs cannot be revoked before `JWT_EXPIRE_MINUTES` (1440m). | `backend/app/core/security.py`, `backend/app/api/deps.py` | Add token `jti` blocklist or `token_version` column on `users` checked in `get_current_user`. |
| `GAP-007` | `AG-RES-005` | User Comprehension & Usability Study | Verification Gap | **P2** | No user study validating how allergy patients interpret `NOT_LISTED_IN_VERIFIED_RECORDS` vs `UNKNOWN`. | `frontend/src/components/ResultView.tsx`, `docs/LIMITATIONS.md` | Conduct structured comprehension study with >=10 target users and refine UI copy if misread as "safe". |
| `GAP-008` | `AG-SEC-005` | Analysis Endpoint Rate Limiting | Configuration-Dependent | **P2** | Only `/auth/login` has app-level throttling; `/api/analyze/*` rate limiting is left to reverse proxy. | `backend/app/api/routes/analyze.py`, `packaged.py`, `restaurant_analysis.py` | Configure Nginx/Render rate limits or per-user app middleware on `/api/analyze/*`. |
| `GAP-009` | `AG-FB-001` | Dual Feedback Systems (Legacy vs Community Workflow A) | Newly Recommended | **P2** | Both `feedback_suggestions` (`/api/feedback`) and `community_reports` (`/api/community/reports`) coexist in parallel. | `routes/feedback.py`, `routes/community.py`, `pages/customer/Profile.tsx`, `pages/community/` | Consolidate or clearly cross-link legacy feedback and Community Workflow A in UI/docs. |
| `GAP-010` | `AG-DOC-001` | Stale Documentation & Discrepancy Cleanup | Newly Recommended | **P2** | `README.md` & `docs/ARCHITECTURE.md` still cite Anthropic Claude and outdated concept/table counts. | `README.md`, `docs/ARCHITECTURE.md`, `audit-report/01_EXECUTIVE_SUMMARY.md` | Update `README.md` and `docs/ARCHITECTURE.md` to match OpenRouter, 48 tables, 209 concepts, and public decision-matrix. |
| `GAP-011` | `AG-IMG-001` | Local HTTP Vision Service (`SmolVLM2`) Deployment | Configuration-Dependent | **P3** | `LocalHttpVisionProvider` is implemented and unit-tested, but no local VLM server is included in `docker-compose.yml`. | `backend/app/packaged/vision.py`, `docker-compose.yml` | Add optional GPU/CPU VLM container profile or deployment guide if offline vision is desired. |
| `GAP-012` | `AG-LOC-001` | Location Privacy Notice & Straight-Line Distance Caveat | Partially Implemented | **P3** | `docs/LIMITATIONS.md` notes a formal privacy notice is still needed before public use. | `docs/LIMITATIONS.md`, `frontend/src/pages/customer/RestaurantCheck.tsx` | Add concise privacy notice beside "Use my location" button. |

---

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

---

# 14 — Repository File Map

## Root & Configuration
- `README.md`, `SECURITY.md`, `.env.example`, `docker-compose.yml`, `render.yaml`, `.github/workflows/ci.yml`
- Root reports: `GEMINI_LLM_IMPLEMENTATION_REPORT.md`, `OPENROUTER_IMPLEMENTATION_REPORT.md`, `LLM_INTEGRATION_FEASIBILITY_AUDIT.md`, `PACKAGED_PIPELINE_OPTIMIZATION_REPORT.md`
- `audit-report/`: 52 historical audit/implementation markdown reports (`01_`–`51_`)
- `docs/`: 18 technical docs (`ARCHITECTURE.md`, `ALGORITHMS.md`, `DATASETS.md`, `EVALUATION.md`, `LIMITATIONS.md`, `RESEARCH_RESULTS.md`, `TEST_MATRIX.md`, `expert-review-sheet.csv`, `experiments/2026-10-31-final/`)
- `test-dataset/food-products/`: 8 sample product images

## Backend (`backend/app/`)
- `main.py`, `cli.py`
- `api/deps.py`: JWT auth, `CurrentCustomer`, `CurrentReviewer`, `CurrentAdmin`, `RestaurantAccess`
- `api/routes/` (19 modules): `account.py`, `admin.py`, `allergens.py`, `analyze.py`, `auth.py`, `community.py`, `community_sharing.py`, `feedback.py`, `history.py`, `indian_platform.py`, `ingredient_images.py`, `knowledge.py`, `packaged.py`, `profile.py`, `public.py`, `restaurant_analysis.py`, `restaurants.py`, `review.py`, `reviewer.py`
- `core/`: `background.py`, `cache.py`, `config.py`, `geo.py`, `limits.py`, `llm.py`, `observability.py`, `security.py`, `similarity.py`, `throttle.py`, `timing.py`
- `db/`: `base.py`, `init_db.py`, `migrate.py`, `session.py`, `upgrade.py`
- `engine/`: `ablation.py`, `assess.py`, `decision_matrix.py`, `explain.py`, `knowledge.py`, `ner.py`, `normalize.py`, `rules.py`, `semantic.py`, `service.py`, `text.py`, `types.py`
- `packaged/`: `barcode.py`, `identity.py`, `images.py`, `ocr.py`, `off.py`, `orchestrator.py`, `pipeline.py`, `snapshots.py`, `vision.py`
- `restaurant/`: `fallback.py`, `feedback.py`, `pipeline.py`, `recipes.py`, `vision.py`
- `sources/`: `base.py`, `label.py`, `open_food_facts.py`, `restaurant.py`, `web.py`
- `knowledge/`: `validation.py`, `workflow.py`
- `review/`: `queue.py`
- `community/`: `service.py`
- `realtime/`: `manager.py`
- `images/`: `discovery.py`, `providers.py`, `security.py`, `stickers.py`
- `services/`: `admin_audit.py`, `indian_platform.py`, `passport_pdf.py`, `users.py`
- `models/`: `allergen.py`, `common.py`, `community.py`, `evidence.py`, `feedback.py`, `indian_platform.py`, `ingredient_image.py`, `knowledge.py`, `restaurant.py`, `review.py`, `user.py`
- `schemas/`: `auth.py`, `restaurant.py`
- `seed/`: `allergen_data.py`, `concept_data.py`, `demo_extended.py`, `foodon_mappings.json`, `indian_seed.py`, `kb_regression.py`, `knowledge_seed.py`, `learning_data.py`, `regulatory_data.py`, `seed.py`, `spelling_data.py`
- `evaluation/` (18 files + `datasets/` + `heldout/`), `migrations/versions/` (`0001`–`0008`), `scripts/` (`map_foodon.py`, `photo_bench.py`), `tests/` (37 test files)

## Frontend (`frontend/`)
- `src/App.tsx`, `src/main.tsx`, `src/styles.css`, `src/styles/tokens.css`
- `src/api/`: `client.ts`, `sync.tsx`, `types.ts`
- `src/auth/AuthContext.tsx`, `src/i18n/`: `I18nContext.tsx`, `en.ts`, `hi.ts`, `mr.ts`
- `src/components/`: `AllergenPicker.tsx`, `Icons.tsx`, `Illustrations.tsx`, `IngredientImage.tsx`, `NotificationBell.tsx`, `PhotoPicker.tsx`, `ResultView.tsx`, `ReviewQueue.tsx`, `ui.tsx`, `useAllergens.ts`, `useLocation.ts`
- `src/pages/`: `Auth.tsx`, `customer/*` (8 files), `dashboard/*` (7 files), `indian/*` (5 files), `community/*` (2 files), `admin/*` (2 files), `reviewer/ReviewerDashboard.tsx`
- `e2e/`: `step_g.cjs`, `walkthrough.cjs`

---

# 15 — Documentation Discrepancy Register

| ID | Document & Location | Historical / Documented Claim | Verified Current Code (`60e820e`) | Resolution |
|---|---|---|---|---|
| `DISC-01` | `README.md:122-125`, `docs/ARCHITECTURE.md:30,128` | States explanation uses `ANTHROPIC_API_KEY` and Claude (`claude-opus-5-5`). | `core/llm.py` & `config.py` use **OpenRouter** (`OpenRouterService`, `OPENROUTER_API_KEY`, `openrouter/free`). Anthropic & Gemini were removed. | **Outdated docs** — current code uses OpenRouter. |
| `DISC-02` | `GEMINI_LLM_IMPLEMENTATION_REPORT.md` | Documents `GeminiService` (`google-genai`, `gemini-2.5-flash`) as current LLM layer. | Replaced on `2026-12-02` by `OpenRouterService` (`OPENROUTER_IMPLEMENTATION_REPORT.md`). | **Superseded** by OpenRouter migration. |
| `DISC-03` | `audit-report/01_EXECUTIVE_SUMMARY.md:27` (`SEC-01`) | Reports `GET /api/knowledge/decision-matrix` fails with `401` when called anonymously. | `knowledge.py:45-48` has **no** `CurrentUser` dependency; endpoint is public as specified in `SECURITY.md:16`. | **Outdated audit finding** — already fixed in current code. |
| `DISC-04` | `audit-report/01_EXECUTIVE_SUMMARY.md:28` (`CQ-01`) | Reports `core/limits.py:13` unconditionally imports POSIX-only `resource`, blocking Windows. | `limits.py:18-21` wraps `import resource` in `try/except ImportError` with `resource = None`. | **Outdated audit finding** — already fixed (`test_limits_windows.py` passes). |
| `DISC-05` | `audit-report/01_EXECUTIVE_SUMMARY.md:4` | States AllergyGuard persists **29** PostgreSQL tables. | Current `backend/app/models/` defines **48** tables across migrations `0001`–`0008`. | **Outdated count** — 19 tables added in Indian Platform, Community, Images & Sharing. |
| `DISC-06` | `README.md:130`, `manifest.json:13-14` | `README` cites `184` concepts / `130+` relations; `manifest.json` cites `203` concepts / `165` relations. | `backend/app/seed/concept_data.py` currently seeds **209** concepts and **173** relations. | **Outdated counts** — KB grew in commit `a7a4061` and later updates. |
| `DISC-07` | `OPENROUTER_IMPLEMENTATION_REPORT.md:30` | Reports 6 `pytest` failures on Windows due to hardcoded Linux DejaVu font path in PDF tests. | `passport_pdf.py:10-15` now checks `C:/Windows/Fonts/Nirmala.ttf` first; `test_role_separation_workflows_pdf.py` passed `3/3` in this audit. | **Resolved** in commit `2b58dcf` / `60e820e`. |
| `DISC-08` | `docs/ARCHITECTURE.md` & GitDiagram | Architecture diagrams omit `indian_platform`, `community`, `community_sharing`, `reviewer`, `ingredient_images`, `realtime`, `orchestrator.py`, `ner.py`, `semantic.py`. | All exist and are wired in `main.py` and `App.tsx`. | **Incomplete diagrams** — see updated diagram in `03_SYSTEM_ARCHITECTURE.md`. |

---

# 16 — Chronological Implementation History

Reconstructed from `git log`, `backend/migrations/versions/`, `docs/`, `audit-report/`, and root implementation reports:

1. **Foundation & Core Pipelines (Parts 1–5, Migration `0001`):** FastAPI + PostgreSQL + Alembic baseline schema, JWT auth, tenant-isolated restaurant dashboard, shared deterministic allergen engine (`R1–R6`), packaged-food pipeline (barcode + Tesseract OCR + Open Food Facts), restaurant pipeline, and React/TS SPA.
2. **Knowledge Layer & Multi-Stage Normalization (Steps A–B):** Added 184+ ingredient concepts, FoodOn mappings (`cd73540`), typed ontology relations, allergen hierarchy (`wheat -> gluten`), EU/US/IN regulatory lists, four-eyes `KnowledgeProposal` workflow with `kb_regression.py`, RapidFuzz fuzzy matching, OCR confusion table, and compound ingredient parsing.
3. **Evidence Fusion, Freshness & External Sources (Steps C–D, Migrations `0002`–`0003`):** Added provenance chains, freshness limits (`365d`/`1095d`), `ProductSnapshot` reformulation detection, `ManufacturerSite` domain allowlist, Brave Search adapter, branch Haversine coordinates (`0003`), and `Assessment` history staleness checks.
4. **Stage 4 Research & Evaluation (`41dc8e4`, `88b4bf3`, `a7a4061`, `2026-10-31`):** Built 9 development datasets (`372` cases), frozen SHA-256 held-out set (`121` cases), B1–B3 baselines, 6 ablation switches, 52-check release gate, and Stage 6 documentation (`bf15a54`).
5. **AllergyGuard 3.0 — Indian Platform (Migration `0004`):** Added 8 tables (`indian_ingredients`, `indian_dishes`, `allergy_passports`, `passport_share_tokens`, `product_comparisons`, `learning_progress`, `community_corrections`, `allergen_awareness_cards`), 3-language UI (`en`, `mr`, `hi`), and Unicode PDF passport.
6. **Community Intelligence & Realtime (Migration `0005`):** Added 10-state `CommunityReport` lifecycle (Workflow A), `RestaurantReportResponse`, `ModerationDecision`, `Notification`, `DomainEvent`, and authenticated WebSocket `ConnectionManager` (`/api/ws`).
7. **Ingredient Image Discovery (Migration `0006`):** Added background discovery via Openverse & Wikimedia Commons with license/relevance validation, local WebP caching, and SVG botanical fallback stickers.
8. **Role Separation & Community Knowledge Sharing (Migration `0007`–`0008`):** Added distinct `reviewer` role (`ReviewerDashboardPage`), two-step recommendation -> admin approval, and Workflow B (`community_contributions` + `community_confirmations`).
9. **Frontend Redesign & UX Polish (`2026-12-01`–`2026-12-02`):** Redesigned layout (`6f3de6e`), short-answer-first `ResultView` (`c6935bf`), and Windows/Linux Unicode PDF font fix (`passport_pdf.py`).
10. **LLM Provider Migrations & Parallel Packaged Pipeline (`2026-12-02`–`2026-12-03`, `10b2672`..`60e820e`):** Replaced Anthropic Claude with Gemini (`GEMINI_LLM_IMPLEMENTATION_REPORT.md`), then migrated to OpenRouter (`OPENROUTER_IMPLEMENTATION_REPORT.md`), added hybrid NER (`ner.py`) and SentenceTransformer/TF-IDF (`semantic.py`), and upgraded packaged-food processing to async parallel-first `orchestrate_packaged_processing` + `IdentityResolver` (`ed70f7f`, `2b58dcf`, `60e820e`).

---

# 17 — Academic and Viva Reference

## 1. Project Novelty & Research Contributions
1. **Asymmetric Safety-First Decision Architecture:** Unlike binary classifiers that treat "not detected" as "absent/safe", AllergyGuard separates `NOT_LISTED_IN_VERIFIED_RECORDS` (Rule `R5`, requiring complete, fresh, verified, identified, conflict-free sources) from `UNKNOWN` (Rules `R3`, `R4`, `R6`).
2. **Traceable Concept & Ontology Reasoning:** Resolves hidden derivatives (*sodium caseinate -> casein -> milk protein -> milk*) via 209 concepts, 173 typed relations, and 93 verified FoodOn mappings (`cd73540`), distinguishing `definite` vs `possible` links.
3. **Conservative Multi-Stage Inference:** OCR correction, RapidFuzz fuzzy matching, and SentenceTransformer/TF-IDF semantic matching are permitted to **add** a cautious allergen warning (`needs_confirmation=True`), never to convert unknown text into a harmless ingredient.
4. **LLM Isolation & Guardrails:** External LLMs (OpenRouter) are restricted to advisory tasks (explanation rewriting, OCR interpretation, dish/product guessing, recipe drafting) and cannot modify `assess()`, `SOURCE_POLICY`, or verified records.
5. **Indian Cuisine & Multilingual Extension:** 28 Indian ingredients, 31 regional dishes, `en`/`mr`/`hi` UI, and server-side Unicode PDF Allergy Passport.

## 2. Algorithm Selection Rationale
- **Why Deterministic Rules (`R1–R6`) over End-to-End ML Classification?** In food allergy decision support, false negatives (missed allergens) are life-threatening and regulatory traceability requires exact provenance (`source`, `ingredient`, `rule`, `relationship_path`). Deterministic rules guarantee 0% unexplained stochastic misses on known rules.
- **Why Hybrid NER + SentenceTransformer/TF-IDF + RapidFuzz?** Covers exact aliases (`1.0`), OCR character confusions (`ocr_correct`), spelling variants (`0.98`), edit-distance typos (`RapidFuzz`), and morphological/semantic similarity (`all-MiniLM-L6-v2` / NumPy TF-IDF n-gram fallback) while keeping all guesses auditable.
- **Why Parallel-First Async Packaged Pipeline?** Barcode decoding (`zxingcpp`) + Open Food Facts lookup finishes faster than Tesseract OCR, allowing progressive lookup and conditional vision escalation without blocking on slow OCR.

## 3. Baseline Comparison Summary (Held-Out Set, 69 Checks)
- **AllergyGuard:** Recall `1.000` (`53/53`), Specificity `0.81` (`13/16`), F1 `0.973`, **0 false negatives**, 3 false positives (over-warnings), `30.4%` Unknown share.
- **B3 (Knowledge Mapping):** Recall `0.717` (`38/53`), **15 FN** (McNemar $p = 6.1 \times 10^{-5}$).
- **B2 (Synonym Matching):** Recall `0.679` (`36/53`), **17 FN** (McNemar $p = 1.5 \times 10^{-5}$).
- **B1 (Exact Name Matching):** Recall `0.358` (`19/53`), **34 FN** (McNemar $p = 1.2 \times 10^{-10}$).

## 4. Likely Examiner Questions & Technically Accurate Answers
1. **Q: Did you train your own deep learning model?**
   - **A:** No. AllergyGuard uses deterministic rules, an ontology graph (209 concepts, 93 FoodOn IDs), RapidFuzz, Tesseract OCR, `zxing-cpp`, optional pretrained `all-MiniLM-L6-v2` embeddings (with a NumPy TF-IDF n-gram fallback), and optional external OpenRouter LLM calls. No neural network was trained from scratch.
2. **Q: How do you prevent an LLM from hallucinating that a food is safe?**
   - **A:** `OpenRouterService` is never called inside `assess()` or `_decide()`. For explanations, `explain.py:_acceptable()` runs regex checks (`_FORBIDDEN`) rejecting safety claims (`"safe to eat"`, `"allergen-free"`, `"no risk"`, `"guarantee"`) and verifies every user allergen and its outcome are preserved; otherwise it falls back to `template_explanation()`.
3. **Q: Why is your `Unknown` rate 30.4% on the held-out set?**
   - **A:** 17 of 69 held-out checks (25%) are genuinely *undeterminable* by ground truth (incomplete/unverified/uncertain sources); AllergyGuard correctly answered `UNKNOWN` on 16 of them, plus 3 cautious over-warnings on unknown ingredients (`rice noodles`, `lemongrass`) and 2 on low-confidence product identity (`H-S32`).
4. **Q: What happens if Open Food Facts or OpenRouter is down?**
   - **A:** `OpenFoodFactsAdapter` uses retries, a 60s circuit breaker, and saved `ProductSnapshot` fallback; if unavailable, the engine relies on label OCR or reports `UNKNOWN` (never `NOT_LISTED`). `OpenRouterService` falls back immediately to deterministic templates/rules on missing keys, timeouts, or HTTP `429`/`5xx`.
5. **Q: Is the system clinically validated?**
   - **A:** No. All evaluation datasets were developer-written (`docs/expert-review-sheet.csv` awaits independent expert review), real-world photo OCR (>=50 photos) is pending, and no clinical or patient comprehension study has been performed.

## 5. Claims That MUST NOT Be Made
- Do **not** claim AllergyGuard guarantees food is safe to eat.
- Do **not** claim AllergyGuard trained a custom neural network or LLM.
- Do **not** claim 100% real-world accuracy (only `53/53` recall on 69 developer-written held-out scenario checks, 95% CI `0.932–1.000`).
- Do **not** claim real-world OCR accuracy is `0.000` CER (that was 25 synthetic generated images).
- Do **not** claim India's FSSAI regulatory list is officially verified (`status=unverified` in seed).

---

# ChatGPT Project Instructions for AllergyGuard

Paste the following instructions into your ChatGPT Project's **Instructions** field when uploading `project-knowledge-base/` files:

---

```text
You are the technical and research assistant for the AllergyGuard project. Your responses must be strictly grounded in the uploaded AllergyGuard Project Knowledge Base (snapshot: branch `main`, commit `60e820e4cbdf8766949e4bb5c0f17563cd543785`, audited 2026-12-11).

RULES YOU MUST FOLLOW:
1. Snapshot & Status Discipline:
   - Treat the knowledge base as a point-in-time repository snapshot (`60e820e`, 2026-12-11).
   - Always distinguish between `FULLY_IMPLEMENTED`, `PARTIALLY_IMPLEMENTED`, `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT`, `DEPRECATED_OR_REPLACED`, and proposed/future features.
   - Clearly label any new or unbuilt functionality you suggest as **Proposed** (not existing).

2. Truth & Evidence Hierarchy:
   - Prefer current verified code and runtime test evidence over older historical reports (note that Anthropic Claude and Google Gemini were replaced by OpenRouter in `core/llm.py`, and the DB now has 48 tables and 209 concepts).
   - Cite relevant knowledge-base files (e.g., `04_AI_ML_NLP_AND_ALGORITHMS.md`, `06_API_REFERENCE.md`) and repository file paths/symbols when answering.
   - Never invent file paths, endpoints, test results, metrics, or implementation details not present in the knowledge base. If something is unverified or blocked (e.g., live DB tests on Windows, real-world >=50 photo OCR), state that explicitly.

3. Food-Allergy Safety Boundaries:
   - Never describe AllergyGuard as guaranteeing that any food is safe to eat.
   - Always preserve the 4 outcomes (`PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, `NOT_LISTED_IN_VERIFIED_RECORDS`) and emphasize that `NOT_LISTED_IN_VERIFIED_RECORDS` is not proof of safety.
   - Never suggest allowing an LLM to override `assess()`, `_decide()`, `SOURCE_POLICY`, or verified ingredient records.

4. AI/ML & Research Honesty:
   - Do not exaggerate AI/ML contributions or describe deterministic rules as trained neural networks. State accurately that AllergyGuard is a hybrid deterministic-first system using ontology/FoodOn traversal, RapidFuzz, Tesseract OCR, `zxing-cpp`, optional pretrained `all-MiniLM-L6-v2` (with NumPy TF-IDF fallback), and optional OpenRouter LLM APIs.
   - Always distinguish benchmark results (52/52 dev release gate; 53/53 recall on 69 developer-written held-out checks; 25 synthetic OCR images) from real-world or clinical validation (neither has been completed yet).

5. Coding & Debugging Support:
   - Before suggesting code changes, identify the exact relevant backend/frontend files, models, routes, and tests from `14_REPOSITORY_FILE_MAP.md` and `06_API_REFERENCE.md`.
   - When the user may have modified the repo since `2026-12-11`, ask for updated repository evidence before assuming current state.
```


---

## Customer Portal Implementation & Verification Addendum (2026-12-11)

- **Audit Coverage:** 515 numbered requirements tracked in [CUSTOMER_PORTAL_ACCEPTANCE_MATRIX.csv](file:///c:/sem5/edi/AllergyGuard/docs/CUSTOMER_PORTAL_ACCEPTANCE_MATRIX.csv) (`512 IMPLEMENTED_AND_VERIFIED`, `3 FUTURE_SCOPE_OR_EXCLUDED`).
- **Key Enhancements:**
  - `analyze_for_user` (`backend/app/engine/service.py`) now honors `use_llm_explanations_by_default=False` across all pipelines (text, restaurant, packaged).
  - History freshness (`backend/app/api/routes/history.py`) now invalidates prior assessments when the customer's saved allergy profile changes.
  - Unregistered restaurant `Check any dish` (`RF-20`/`RF-21`/`RF-22`) makes `restaurant_name` optional and accepts `known_ingredients` + `staff_notes` as unverified customer/staff evidence.
  - Dedicated `/account` page (`AccountSettingsPage`) added for Change Password (`POST /api/auth/change-password`), Notification Preferences, Privacy Notices, Data Export, and Account Deletion.
  - Fixed 6 double `/api/api/community/` paths in `CommunityWorkflows.tsx`.
- **Final Verified Suites:** `559 passed` in Docker `test-runner` (`pytest -q`), `52/52` release gate (`python -m app.evaluation`), `tsc -b && vite build` (86 modules), and Playwright Chrome E2E (`customer_portal_e2e.cjs`, 0 console/page/404 errors).
