# AllergyGuard: Real-World Validation Status

**Date:** 2026-12-02

---

## 1. Real-World 50-Photo OCR Validation

- **Status:** **PENDING (External Dataset Required)**
- **What is implemented and ready:**
  - `backend/app/evaluation/ocr_eval.py` supports real `.jpg`, `.jpeg`, `.png`, and `.webp` label photographs via `manifest.json`.
  - `--init-manifest DIR` scaffolds `manifest.json` from a folder of real photos.
  - Evaluates Character Error Rate (`CER`), Word Error Rate (`WER`), normalized ingredient extraction precision/recall, `allergen_recall`, per-condition breakdowns (`curved`, `glare`, `low_light`, etc.), and character confusion counts.
  - `docs/OCR_REAL_WORLD_EVALUATION.md` documents the exact collection and execution protocol.
- **What is required to close this gate:**
  - Collect >= 50 real packaged-food label photographs across varied lighting, curvature, and packaging materials, manually transcribe the printed `reference` ingredient statements, and run `python -m app.evaluation.ocr_eval <dir> --report docs/ocr-evaluation-real.md`.
- **Synthetic baseline note:** `docs/ocr-evaluation-generated.md` measures 25 synthetic images only and is **not** counted as real-world validation.

---

## 2. Independent Expert Review (`docs/expert-review-sheet.csv`)

- **Status:** **PENDING (External Specialist Review Required)**
- **What is implemented and ready:**
  - `docs/expert-review-sheet.csv` contains **255 benchmark cases** (`86` development, `169` held-out) with original developer `label` and `justification` columns preserved intact.
  - `backend/app/evaluation/expert_review.py` computes reviewed vs. pending counts, agreement rate, per-set breakdown, and lists every disagreement for adjudication.
  - `docs/EXPERT_REVIEW_WORKFLOW.md` documents the non-destructive reviewer workflow.
  - Current run output on `docs/expert-review-sheet.csv`: `Total rows: 255 | Reviewed: 0 | Pending: 255 | Agreement rate: n/a (no rows reviewed)`.
- **What is required to close this gate:**
  - An independent food-safety specialist or registered dietitian must record `yes`/`no` verdicts and notes in a copy of `docs/expert-review-sheet.csv`, followed by `python -m app.evaluation.expert_review <reviewer-file.csv>`.

---

## 3. Summary Readiness Assessment

AllergyGuard's software implementation, deterministic safety engine (`PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, `NOT_LISTED_IN_VERIFIED_RECORDS`), multilingual UI (`en`, `mr`, `hi`), privacy/isolation controls, and failure-recovery flows are **verified and ready for controlled user & expert evaluation**, subject to the two external validation gates above.
