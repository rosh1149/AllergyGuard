# 11 — Prioritized Implementation Roadmap

| Priority | Action Item | Affected Files | Effort | Expected Impact |
|---|---|---|---|---|
| **P1** | Make `GET /api/knowledge/decision-matrix` public (or update `SECURITY.md` to match) | `backend/app/api/routes/knowledge.py:46` or `SECURITY.md:66` | Low | Eliminates doc/implementation mismatch (`401` vs public) |
| **P1** | Guard `import resource` in `limits.py` for Windows compatibility (`try: import resource except ImportError: resource = None`) | `backend/app/core/limits.py:13,93` | Low | Allows native Windows backend startup without Docker |
| **P1** | Collect 50+ real packaged-food label photos and run `python -m app.evaluation.ocr_eval` | `backend/app/evaluation/ocr_eval.py`, `docs/` | Medium | Establishes real-world OCR accuracy (CER/WER/allergen recall) |
| **P1** | Complete independent expert review of `docs/expert-review-sheet.csv` (255 rows) | `docs/expert-review-sheet.csv` | Medium | Removes single-annotator bias from research evaluation |
| **P2** | Verify India FSSAI 2020 allergen list against gazetted regulation and mark `verified` | `backend/app/seed/regulatory_data.py` | Low | Closes `unverified` regulatory list gap |
| **P2** | Add reverse-proxy `limit_req` in `nginx.conf` for `/api/auth/` and `/api/analyze/` | `frontend/nginx.conf` | Low | Protects analysis & auth endpoints from abuse |
| **P2** | Back login throttling & circuit breakers with Redis when scaling >1 worker | `backend/app/core/throttle.py`, `sources/base.py` | Medium | Enables safe horizontal scaling |
| **P3** | Configure `ANTHROPIC_API_KEY` & `WEB_SEARCH_API_KEY` in staging to live-test LLM vision, explanations, and Brave search | `.env` | Low | Unlocks optional AI/search pathways |
