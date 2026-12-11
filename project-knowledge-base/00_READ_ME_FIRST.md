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
3. **Database models and applied migrations** (`backend/app/models/`, `backend/migrations/versions/0001`–`0008`).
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
