# AllergyGuard AI/ML Implementation Report

**Date:** 2026-12-02  
**Project:** `C:\sem5\edi\AllergyGuard`

---

## 1. Implemented Components

1. **Semantic Ingredient Matching (`backend/app/engine/semantic.py`, `backend/app/core/config.py`)**
   - Supports `sentence-transformers/all-MiniLM-L6-v2` (CPU) with automatic per-`KnowledgeBase` cached normalized embedding matrices.
   - Includes a built-in deterministic **NumPy subword character 3–5-gram + word unigram/bigram TF-IDF** cosine similarity fallback (`_TfidfNgramEncoder`) when `sentence-transformers` is unavailable or offline.
   - Distinguishes `semantic` matches (above threshold and margin, `effective_threshold = 0.78` for `sentence_transformers` or `0.62` for `tfidf_ngram`) from `unverified_candidate` and `none`.
   - Enforces the safety invariant: semantic similarity **never** marks an unknown ingredient as harmless (`no_known_allergen`) and **never** overrides look-alike exclusions (`kb._exclusions`, e.g., `shea butter`, `coconut milk`, `cocoa butter`, `buckwheat`).

2. **Hybrid Ingredient Named Entity Recognition (`backend/app/engine/ner.py`)**
   - Extracts typed entities with exact character offsets (`start`, `end`), extraction method, non-fabricated confidence, `allergen_hint`, `concept_slug`, and `foodon_id`:
     - `QUANTITY` (`12%`, `200 g`, `less than 2%`)
     - `ADDITIVE` (`E322`, `INS 322`, `emulsifier`, `stabilizer`)
     - `DERIVATIVE` (`sodium caseinate`, `whey protein concentrate`, `hydrolyzed wheat protein`, `peanut flour`, `soy protein isolate`)
     - `ALLERGEN_TERM` (KB-linked direct allergens)
     - `INGREDIENT` (general food ingredient spans)

3. **OCR Pipeline & Normalization Integration (`backend/app/packaged/ocr.py`, `backend/app/engine/normalize.py`)**
   - Added `clean_ocr_artifacts()` in `ocr.py` to normalize bullet/pipe separators (`•`, `·`, `|`), glued parentheses (`soy(lecithin)` → `soy (lecithin)`), slash-separated ingredients, and `INS` additive codes (`INS 322` → `E322`) with traceable notes.
   - Integrated `semantic_match()` into `normalize_item()` after `exact`, `spelling`, `ocr_correction`, and `fuzzy` stages.
   - Added `needs_confirmation`, `semantic_score`, and `semantic_backend` to `NormalizedIngredient`, `IngredientResolution`, and `EvidenceRef`.

4. **Claude API RAG Grounding & Assessment Transparency (`backend/app/engine/explain.py`, `backend/app/engine/assess.py`, `backend/app/engine/types.py`)**
   - Enhanced `_llm_payload()` to pass retrieved KB evidence chains, `foodon_id` references, `match_method`, and `needs_confirmation` flags to Claude without sending unnecessary personal data.
   - Added `explanation_grounding` (`mode`: `"claude_rag"` or `"deterministic_template"`, `llm_available`, `evidence_items`, `foodon_concepts`, `manual_confirmation_needed`) and `extracted_entities` to `AnalysisResult`.

5. **Frontend Integration (`frontend/src/api/types.ts`, `frontend/src/components/ResultView.tsx`)**
   - Added `"semantic"` to `METHODS` (`"semantic match (needs confirmation)"`) and `"needs manual confirmation"` indicators on `EvidenceLine`.
   - Added **Explanation Grounding** metadata and a collapsible **Detected Ingredient Entities (NER)** panel in `ResultView.tsx` using existing design tokens and components.
