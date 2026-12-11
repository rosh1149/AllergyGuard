# 11 — Testing and Runtime Verification

## 1. Checks Executed During This Audit (`2026-12-11`, Commit `60e820e`)

| Check | Command | Environment | Exit | Result |
|---|---|---|---|---|
| **Frontend Typecheck & Build** | `cd frontend; npm run typecheck; npm run build` | Windows, Node/Vite `7.3.7`, TS `5.9.3` | `0` | **PASSED**: `tsc -b` 0 errors; `vite build` 85 modules in `3.48s`. |
| **52-Check Safety Release Gate** | `cd backend; python -m app.evaluation` | Windows, Python `3.12.10`, `sentence-transformers` loaded | `0` | **PASSED**: `Release gate PASSED: 52/52 checks passed.` |
| **LLM, AI/ML, Parallel Packaged & Role/PDF Tests** | `cd backend; python -m pytest tests/test_openrouter_llm.py tests/test_ai_ml_enhancements.py tests/test_packaged_parallel_pipeline.py tests/test_role_separation_workflows_pdf.py --noconftest -q` | Windows, Python `3.12.10`, SQLite/mocks (`--noconftest`) | `0` | **PASSED**: `23 passed, 1 warning in 48.46s`. |
| **Core Engine, Knowledge, Safety, OCR & Eval Unit Tests** | `cd backend; python -m pytest tests/test_engine.py tests/test_evidence.py tests/test_normalization.py tests/test_knowledge.py tests/test_evaluation.py tests/test_heldout_frozen.py tests/test_locked_safety_spec.py tests/test_ocr_and_dedup.py tests/test_ocr_eval_tooling.py tests/test_limits_windows.py --noconftest -q` | Windows, Python `3.12.10` (`--noconftest`) | `1` | **257 passed, 14 errors** (all 14 errors are `fixture 'client' not found` on DB-backed API tests because `--noconftest` skips `conftest.py`). |
| **DB-Backed Security Tests** | `cd backend; python -m pytest tests/test_security.py -q` | Windows, `localhost:5432` | `1` | **1 passed, 16 errors**: `OperationalError: FATAL: password authentication failed for user "allergyguard"` on `allergyguard_test`. |
| **Tesseract Binary Check** | `where.exe tesseract` | Windows host | `1` | **Not installed** on PATH on this Windows host. |

**Audit-Verified Total:** **280 unit/mock/evaluation tests passed** (`23 + 257`), **52/52 release gate checks passed**, and **frontend `tsc -b && vite build` passed**.

## 2. Verification Blockers on Audit Host
1. **PostgreSQL `allergyguard_test` Auth Failure:** Port `5432` is listening, but the `allergyguard` test credentials failed authentication. All DB-dependent integration tests (`test_security.py`, `test_stage1`–`5`, `test_migrations.py`, `test_dashboard.py`, `test_feedback.py`, `test_community_intelligence_e2e.py`, etc.) could not be executed locally.
2. **Tesseract Binary Missing:** Live OCR image extraction was not executed locally (unit tests mock or skip binary-dependent paths).
3. **No Live External API Keys:** `OPENROUTER_API_KEY` and `WEB_SEARCH_API_KEY` were not tested against live remote APIs.

## 3. Historical Test Evidence (Not Re-Executed in This Audit)
- `OPENROUTER_IMPLEMENTATION_REPORT.md` (`2026-12-02`): Reported `342 passed, 4 skipped, 138 errors, 6 failed` with `--noconftest` (6 failures were Linux font path `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf` checks on Windows, since updated in `passport_pdf.py` to check `C:/Windows/Fonts/Nirmala.ttf` first).
- `audit-report/51_FINAL_INTEGRATION_AND_REGRESSION_REPORT.md` (`2026-12-02`): Reported `test_community_intelligence_e2e.py` `2/2 passed` and `test_role_separation_workflows_pdf.py` `3/3 passed`.
- `audit-report/01_EXECUTIVE_SUMMARY.md` (`2026-12-01`): Reported live Docker Compose E2E verification against PostgreSQL 16 and `world.openfoodfacts.org`.
- `.github/workflows/ci.yml`: Configured to run `safety-gate`, `backend-tests` (with PostgreSQL 16 + `tesseract-ocr` + `fonts-lohit-deva`), and `frontend` on every push/PR.
