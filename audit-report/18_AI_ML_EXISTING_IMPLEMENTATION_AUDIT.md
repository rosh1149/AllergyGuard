# AllergyGuard AI/ML Existing Implementation Audit

**Date:** 2026-12-02  
**Scope:** Backend AI/ML, NLP, OCR, Fuzzy Matching, Ontology Reasoning, and Claude LLM Integration (`C:\sem5\edi\AllergyGuard`)

---

## 1. Executive Summary

AllergyGuard already has a strong **deterministic safety engine**, a **multi-hop FoodOn-backed ontology graph**, **Tesseract OCR with image preprocessing**, **RapidFuzz fuzzy matching**, and **optional Claude API integration** for explanation rewriting and photo product identification. However, its ingredient understanding is currently limited to **regex cleaning, exact/alias lookup, character-confusion OCR rules, and string-edit RapidFuzz matching**. It lacks **semantic embedding matching**, **structured Ingredient Named Entity Recognition (NER)**, **RAG-grounded evidence context in explanations**, and a **labeled NLP/ML evaluation benchmark**.

---

## 2. Detailed Component Inventory

| Component | Status | Location | What Exists Today | Gaps / Limitations |
| :--- | :--- | :--- | :--- | :--- |
| **Image Preprocessing & Deskewing** | **Implemented & Working** | `backend/app/packaged/images.py` | EXIF transpose, blur (`BLUR_THRESHOLD=60.0`), darkness (`DARK_THRESHOLD=70`), contrast (`MIN_CONTRAST=80`), projection-profile deskewing (`estimate_skew`). | Adequate for label photos; no changes needed to core validation. |
| **Tesseract OCR & Section Extraction** | **Implemented & Working** | `backend/app/packaged/ocr.py`, `backend/Dockerfile` | `tesseract-ocr` + `tesseract-ocr-eng`, `pytesseract.image_to_data(..., config="--psm 6")`, mean word confidence, `extract_ingredient_section` with OCR-tolerant heading regex. | No structured cleaning of label artifacts (`INS 322`, stray bullets, broken slashes) or explicit per-ingredient manual-confirmation flags for low-confidence OCR/semantic candidates. |
| **Rule-Based OCR Character Correction** | **Implemented & Working** | `backend/app/engine/normalize.py` (`ocr_correct`, `_ocr_variants`) | 1–2 edit character confusions (`rn`→`m`, `l`→`i`, `1`→`l`, `cl`→`d`, `0`→`o`, etc.), accepted only on unique KB word hit while preserving already-found allergens. | Limited to known single-word dictionary hits; cannot recover multi-word phrasing or semantic variants. |
| **RapidFuzz Fuzzy String Matching** | **Implemented & Working** | `backend/app/engine/normalize.py` (`fuzzy_correct`, `fuzzy_candidates`), `requirements.txt` (`rapidfuzz==3.14.6`) | Phrase-level (`fuzzy_phrase_threshold=90`) and word-level (`fuzzy_word_threshold=88`, `fuzzy_min_length=5`, `fuzzy_margin=3`) matching; safety rule keeps harmless guesses as `suggestion` only. | Purely lexical (edit distance); fails when words differ lexically but mean the same thing (e.g., `dried milk solids` vs `milk powder`, `groundnut paste` vs `peanut butter`). |
| **FoodOn Ontology & Knowledge Graph** | **Implemented & Working** | `backend/app/engine/knowledge.py`, `backend/app/models/knowledge.py`, `backend/app/engine/service.py` | Typed relations (`derived_from`, `is_a`, `contains_component`, `associated_with_allergen`, `is_regulated_as`, `protein_of`) up to `MAX_DEPTH=6`, `definite` vs `possible` certainty, `AllergenParent` hierarchy, `foodon_id`, homonyms, exclusions. | Well-structured; serves as the authoritative verification target for any semantic/NER candidate. |
| **Deterministic Assessment Engine** | **Implemented & Working** | `backend/app/engine/assess.py`, `types.py`, `rules.py`, `ablation.py` | 4 strict outcomes (`PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, `NOT_LISTED_IN_VERIFIED_RECORDS`), `SOURCE_POLICY`, freshness, conflict detection, ablation flags. | Must remain 100% deterministic; ML/NLP/LLM must never override outcomes. |
| **Claude API Integration (Explanation & Vision)** | **Implemented & Working (Optional)** | `backend/app/core/llm.py`, `backend/app/engine/explain.py`, `backend/app/packaged/vision.py` | `anthropic==2.3.0`, `get_client()` returns `None` when `ANTHROPIC_API_KEY` is empty; `llm_explanation` uses `_SYSTEM_PROMPT` + `_FORBIDDEN` safety regex + allergen-retention check + `template_explanation` fallback; `identify_product` uses Claude Vision. | `_llm_payload` omits retrieved KB concept/relationship-path evidence and FoodOn IDs (limited RAG grounding); frontend does not clearly indicate `llm` vs `template` grounding/fallback or semantic/NER details. |
| **Semantic Ingredient Matching** | **Missing** | — | None. | No dense embedding or semantic similarity matcher (`all-MiniLM-L6-v2` / TF-IDF fallback) with cached KB vectors, similarity thresholds, and `unverified_candidate` / `semantic` distinction. |
| **Ingredient Named Entity Recognition (NER)** | **Missing** | — | Only regex/bracket splitting (`parse_ingredients`) which strips `%` and normalizes E-numbers without returning entity spans or types. | No NER module extracting `INGREDIENT`, `ALLERGEN_TERM`, `ADDITIVE`, `DERIVATIVE`, and `QUANTITY` entities with character offsets, method, and confidence. |
| **NLP / ML Evaluation Benchmark** | **Missing** | `backend/app/evaluation/ocr_eval.py` | `ocr_eval.py` evaluates CER/WER and item recall; 52-check gate tests deterministic safety rules. | No labeled dataset or evaluation script measuring NER + semantic matching Precision, Recall, F1, false-positive/false-negative rates, and latency. |

---

## 3. Architectural Constraints Verified

1. **Docker & Runtime Environment**: `backend/Dockerfile` uses `python:3.12-slim` with `tesseract-ocr` and `tesseract-ocr-eng`. Heavy GPU/CUDA frameworks (e.g., full PyTorch CUDA wheels) are impractical for this slim container unless CPU-only or lightweight ONNX/scikit-learn/char-ngrams + optional `sentence-transformers` is supported cleanly with a fast deterministic fallback.
2. **Safety Invariant**: `normalize.py` enforces that inference stages (`ocr_correction`, `fuzzy`) may only auto-accept when the match resolves to `allergen_linked` or `possible_allergen`; harmless guesses stay unresolved with `suggestion`. Any new **semantic** stage must follow this same safety rule and additionally mark uncertain semantic matches for **manual confirmation** rather than treating semantic similarity as proof of allergen equivalence.
3. **Graceful Degradation**: `config.py` explicitly documents: *"Empty key = feature falls back to non-AI behaviour."* Both Claude API and any local embedding model must degrade gracefully without breaking `/api/analyze`, `/api/packaged/analyze`, or `/api/restaurant-analysis`.
