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
