# 07 — AI/ML & Research Implementation Verification

## 1. Nature of the Core Engine (No Black-Box ML Classifier)
AllergyGuard's allergen detection and decision engine (`backend/app/engine/`) is **deliberately deterministic and symbolic/rule-based**, not a trained neural or statistical classifier:
- **Normalization (`normalize.py`):** Rule-based text cleaning, deterministic OCR confusion table (`OCR_CONFUSIONS`, up to 2 substitutions per word, accepted only when uniquely matching a known word), curated spelling table (`spelling_data.py`), exact alias lookup, and **RapidFuzz** similarity (`fuzzy_phrase_threshold=90`, `fuzzy_word_threshold=88`, `fuzzy_min_length=5`, `fuzzy_margin=3`).
  - *Safety Rule Verified:* Guesses from OCR correction and fuzzy matching may **add** an allergen finding, but never turn unknown text into "no known allergen."
- **Ontology & Knowledge Graph (`knowledge.py`, `seed/concept_data.py`):** 184 curated concepts across 8 `ConceptType`s, 500+ aliases, 130+ typed relations (`derived_from`, `is_source_of`, `is_a`, `contains_component`, `contains_protein`, `is_regulated_as`, `associated_with_allergen`), 93 FoodOn IDs (mapped against FoodOn commit `cd73540`, 2026-09-20), and `knowledge/validation.py` enforcing 8 graph invariants (acyclic, type-safe, direction-safe, no definite unstated sources).
- **Decision Engine (`assess.py`, `rules.py`, `types.py`):** Driven by `SOURCE_POLICY` and strict priority rules `R1`–`R6`. Missing/stale/incomplete/unverified evidence blocks `NOT_LISTED_IN_VERIFIED_RECORDS` (`B.no_eligible_source` / `B.list_mismatch`).

## 2. Optional AI (LLM) Components
All LLM features use Anthropic's Python SDK (`app/core/llm.py`, `DEFAULT_MODEL = "claude-opus-5-5"`):
1. **Explanation Rewriter (`app/engine/explain.py`):** Always produces `template_explanation()` first. When `ANTHROPIC_API_KEY` is set, Claude rewrites from JSON only, and `_acceptable()` rejects the output if `_FORBIDDEN` regex matches any safety claim (`safe to eat`, `allergen-free`, `no risk`, `guarantee`) or omits any of the user's allergens.
2. **Packaged Product Vision (`app/packaged/vision.py`):** Structured output (`ProductGuess`) to read brand/name/variant/size/barcode from up to 3 photos.
3. **Restaurant Dish Vision (`app/restaurant/vision.py`):** Structured output to pick a menu item; **capped at `PHOTO_ONLY_CAP = 0.6`**, below `MIN_IDENTITY_CONFIDENCE = 0.7`, so a photo alone can never support `NOT_LISTED`.
4. **Public Recipe Fallback (`app/restaurant/fallback.py`):** Uses Claude `web_search_20260209` tool for unregistered restaurants or unmatched dishes; outputs are sanitized and marked `public_recipe` (candidate only, never `PRESENT` or `NOT_LISTED`).

**Audit Finding on LLM:** In the running environment, `ANTHROPIC_API_KEY` is empty, so all LLM paths are **BLOCKED** for live runtime testing; however, the deterministic template fallback was **verified live** (`explanation_source: "template"`). Also note `DEFAULT_MODEL = "claude-opus-5-5"` in `app/core/llm.py` — ensure this model ID is valid for the target Anthropic account when enabling an API key.

## 3. Research Evaluation & Benchmark Verification

| Benchmark / Experiment | Scope | Verified Result | Notes & Limitations |
|---|---|---|---|
| **Development Safety Gate** (`python -m app.evaluation`) | 9 datasets, 372 cases, 401 checks | **PASS (52/52 checks)** — executed live in `allergyguard-backend-1` on 2026-12-01 | Optimistic (used during development); "pean0ts" remains a documented `0→u` OCR non-correction |
| **Frozen Held-Out Experiment** (`docs/experiments/2026-10-31-final/report.md`) | 121 cases, 169 checks (69 scenario checks) | Recall **53/53 = 1.000** (95% CI 0.932–1.000), **0 FN**, **3 FP**, 30.4% Unknown | Outperformed B1 (34 FN), B2 (17 FN), B3 (15 FN), McNemar $p \le 6.1 \times 10^{-5}$. Single developer annotator; Stage 5 fixes were applied *after* this run |
| **Ablation Study** (`app/engine/ablation.py`) | 6 ablations on held-out + dev sets | Removing `uncertainty` caused **10 FN** (held-out) & 19 unsafe absences (dev); `source_reliability` **3 FN**; `ontology` **2 FN** | Proves uncertainty handling is the primary safety mechanism |
| **OCR Evaluation** (`app/evaluation/ocr_eval.py`) | 5 generated labels × 5 conditions | Tilted (4°) CER dropped from `0.066` to `0.000` after deskew + tolerant heading | **Generated images only**; real-world photo accuracy (50+ real labels) is **NOT VERIFIED** |
