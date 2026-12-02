# AllergyGuard AI/ML Evaluation Results

**Date:** 2026-12-02  
**Evaluation Script:** `backend/app/evaluation/nlp_eval.py`  
**Unit/Integration Tests:** `backend/tests/test_ai_ml_enhancements.py`  
**Safety Release Gate:** `backend/app/evaluation/__main__.py`

---

## 1. Labeled NLP / ML Benchmark (`python -m app.evaluation.nlp_eval`)

- **Dataset Size:** 10 labeled test cases (exact, OCR-distorted, semantic variants, derivatives, look-alike false-positive traps, additives, unknown).
- **Allergen Detection Performance:**
  - **Precision:** `1.0000` (TP=10, FP=0)
  - **Recall:** `1.0000` (FN=0)
  - **F1 Score:** `1.0000`
- **NER Entity Extraction Performance:**
  - **Precision:** `0.8667` (TP=26, FP=4)
  - **Recall:** `0.8667` (FN=4)
  - **F1 Score:** `0.8667`
- **Latency:**
  - **Average Latency:** `1060.15 ms` (includes one-time `all-MiniLM-L6-v2` model load of `10503.88 ms` on the first call; subsequent cached calls complete in ~`10 ms`).

---

## 2. Automated Verification Results

| Check | Command | Result |
| :--- | :--- | :--- |
| **AI/ML Unit & Integration Suite** | `python -m pytest --noconftest tests/test_ai_ml_enhancements.py -v` | **7/7 passed** (30.98s) |
| **52-Check Safety Release Gate** | `python -m app.evaluation` | **52/52 checks passed** |
| **Frontend Production Build** | `npm run build` (`tsc -b && vite build`) | **Passed** (0 errors, 1.60s) |

---

## 3. Resource & Deployment Practicality

- **Docker (`python:3.12-slim`)**: The built-in `tfidf_ngram` NumPy semantic index requires **zero additional Docker dependencies** (`numpy` and `rapidfuzz` are already in `backend/requirements.txt`) and adds negligible memory overhead.
- **Optional Dense Transformer (`sentence-transformers/all-MiniLM-L6-v2`)**: Runs on CPU when `sentence-transformers` is installed (verified locally in Python 3.12), and falls back automatically to `tfidf_ngram` if absent or offline.
- **Docker Daemon Note**: Docker Desktop was not running on the host during this session, so the backend tests and 52-check gate were executed directly in the local Python 3.12 environment (`--noconftest` for DB-independent engine tests), and the frontend build was verified with `npm run build`.
