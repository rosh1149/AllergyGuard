# 01 — Executive Summary: AllergyGuard Project Audit

## 1. Overall Health & Verdict
AllergyGuard is a **genuinely functional, well-engineered, safety-first full-stack application** running cleanly across Docker Compose (`postgres:16-alpine`, FastAPI/Uvicorn, Nginx + React 19/TypeScript). Unlike typical prototype projects, it contains **zero `TODO`/`FIXME`/`STUB` markers**, enforces strict tenant isolation and role boundaries, persists 29 normalized PostgreSQL tables via transactional Alembic migrations, and implements a deterministic, ontology-backed allergen reasoning engine that passes **52/52 checks** on its development safety gate (`python -m app.evaluation`, verified live inside `allergyguard-backend-1`).

## 2. Final Feature Status Summary

| Status | Count |
|---|---:|
| **PASS** (Tested live & working) | 28 |
| **PARTIAL** (Working with unverified/incomplete scope) | 4 |
| **FAIL** (Mismatched with documented spec) | 1 |
| **NOT IMPLEMENTED** | 0 |
| **NOT VERIFIED** (Implemented, not executed in this audit) | 7 |
| **BLOCKED** (Missing external API keys / container exclusions) | 4 |
| **Total Identified Features** | **44** |

## 3. Major Strengths
1. **Asymmetric Safety Architecture:** Missing, stale, incomplete, or unverified evidence **never** produces a "safe" or `NOT_LISTED_IN_VERIFIED_RECORDS` result (`R1–R6` in `app/engine/rules.py` and `assess.py`).
2. **Live End-to-End Pipelines:** Verified live on 2026-12-01 against PostgreSQL 16 and `world.openfoodfacts.org`:
   - Text analysis (`sodium caseinate` → `milk`, `cocoa butter` ≠ `milk`, `May contain peanuts` → `POSSIBLE_CROSS_CONTACT`, unknown → `UNKNOWN`).
   - Packaged food barcode lookup (`5000159407236` → `Mars`, `0.95` confidence, `PRESENT`).
   - Restaurant dish check (`Spice Route Kitchen` → `Butter Chicken`, `verified`, `PRESENT`).
3. **Research Rigor:** Frozen SHA-256 held-out set (`53/53` recall, 0 false negatives, McNemar $p \le 6.1 \times 10^{-5}$ vs B1–B3 baselines) + 6 ablation studies.

## 4. Critical & Notable Findings
1. **FAIL (`SEC-01` / `F-28`):** `GET /api/knowledge/decision-matrix` returns `401 Unauthorized` when called anonymously (`knowledge.py:46` requires `CurrentUser`), contradicting `SECURITY.md` ("What works without signing in... the published decision matrix").
2. **Windows Native Portability (`CQ-01`):** `backend/app/core/limits.py:13` unconditionally imports `resource` (POSIX-only), which blocks running the backend natively on Windows without Docker.
3. **Real-World OCR & Expert Review Pending:** OCR accuracy has only been measured on synthetic generated images (no 50+ real label photo set yet), `docs/expert-review-sheet.csv` (255 rows) awaits independent expert verdicts, and India's FSSAI list remains `unverified`.
4. **Optional AI/Web Features Blocked Without Keys:** Claude LLM explanations/vision and Brave web search are cleanly coded with deterministic fallbacks, but blocked in runtime without `ANTHROPIC_API_KEY` and `WEB_SEARCH_API_KEY`.
