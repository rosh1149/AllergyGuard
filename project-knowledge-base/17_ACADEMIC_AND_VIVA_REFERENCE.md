# 17 — Academic and Viva Reference

## 1. Project Novelty & Research Contributions
1. **Asymmetric Safety-First Decision Architecture:** Unlike binary classifiers that treat "not detected" as "absent/safe", AllergyGuard separates `NOT_LISTED_IN_VERIFIED_RECORDS` (Rule `R5`, requiring complete, fresh, verified, identified, conflict-free sources) from `UNKNOWN` (Rules `R3`, `R4`, `R6`).
2. **Traceable Concept & Ontology Reasoning:** Resolves hidden derivatives (*sodium caseinate -> casein -> milk protein -> milk*) via 209 concepts, 173 typed relations, and 93 verified FoodOn mappings (`cd73540`), distinguishing `definite` vs `possible` links.
3. **Conservative Multi-Stage Inference:** OCR correction, RapidFuzz fuzzy matching, and SentenceTransformer/TF-IDF semantic matching are permitted to **add** a cautious allergen warning (`needs_confirmation=True`), never to convert unknown text into a harmless ingredient.
4. **LLM Isolation & Guardrails:** External LLMs (OpenRouter) are restricted to advisory tasks (explanation rewriting, OCR interpretation, dish/product guessing, recipe drafting) and cannot modify `assess()`, `SOURCE_POLICY`, or verified records.
5. **Indian Cuisine & Multilingual Extension:** 28 Indian ingredients, 31 regional dishes, `en`/`mr`/`hi` UI, and server-side Unicode PDF Allergy Passport.

## 2. Algorithm Selection Rationale
- **Why Deterministic Rules (`R1–R6`) over End-to-End ML Classification?** In food allergy decision support, false negatives (missed allergens) are life-threatening and regulatory traceability requires exact provenance (`source`, `ingredient`, `rule`, `relationship_path`). Deterministic rules guarantee 0% unexplained stochastic misses on known rules.
- **Why Hybrid NER + SentenceTransformer/TF-IDF + RapidFuzz?** Covers exact aliases (`1.0`), OCR character confusions (`ocr_correct`), spelling variants (`0.98`), edit-distance typos (`RapidFuzz`), and morphological/semantic similarity (`all-MiniLM-L6-v2` / NumPy TF-IDF n-gram fallback) while keeping all guesses auditable.
- **Why Parallel-First Async Packaged Pipeline?** Barcode decoding (`zxingcpp`) + Open Food Facts lookup finishes faster than Tesseract OCR, allowing progressive lookup and conditional vision escalation without blocking on slow OCR.

## 3. Baseline Comparison Summary (Held-Out Set, 69 Checks)
- **AllergyGuard:** Recall `1.000` (`53/53`), Specificity `0.81` (`13/16`), F1 `0.973`, **0 false negatives**, 3 false positives (over-warnings), `30.4%` Unknown share.
- **B3 (Knowledge Mapping):** Recall `0.717` (`38/53`), **15 FN** (McNemar $p = 6.1 \times 10^{-5}$).
- **B2 (Synonym Matching):** Recall `0.679` (`36/53`), **17 FN** (McNemar $p = 1.5 \times 10^{-5}$).
- **B1 (Exact Name Matching):** Recall `0.358` (`19/53`), **34 FN** (McNemar $p = 1.2 \times 10^{-10}$).

## 4. Likely Examiner Questions & Technically Accurate Answers
1. **Q: Did you train your own deep learning model?**
   - **A:** No. AllergyGuard uses deterministic rules, an ontology graph (209 concepts, 93 FoodOn IDs), RapidFuzz, Tesseract OCR, `zxing-cpp`, optional pretrained `all-MiniLM-L6-v2` embeddings (with a NumPy TF-IDF n-gram fallback), and optional external OpenRouter LLM calls. No neural network was trained from scratch.
2. **Q: How do you prevent an LLM from hallucinating that a food is safe?**
   - **A:** `OpenRouterService` is never called inside `assess()` or `_decide()`. For explanations, `explain.py:_acceptable()` runs regex checks (`_FORBIDDEN`) rejecting safety claims (`"safe to eat"`, `"allergen-free"`, `"no risk"`, `"guarantee"`) and verifies every user allergen and its outcome are preserved; otherwise it falls back to `template_explanation()`.
3. **Q: Why is your `Unknown` rate 30.4% on the held-out set?**
   - **A:** 17 of 69 held-out checks (25%) are genuinely *undeterminable* by ground truth (incomplete/unverified/uncertain sources); AllergyGuard correctly answered `UNKNOWN` on 16 of them, plus 3 cautious over-warnings on unknown ingredients (`rice noodles`, `lemongrass`) and 2 on low-confidence product identity (`H-S32`).
4. **Q: What happens if Open Food Facts or OpenRouter is down?**
   - **A:** `OpenFoodFactsAdapter` uses retries, a 60s circuit breaker, and saved `ProductSnapshot` fallback; if unavailable, the engine relies on label OCR or reports `UNKNOWN` (never `NOT_LISTED`). `OpenRouterService` falls back immediately to deterministic templates/rules on missing keys, timeouts, or HTTP `429`/`5xx`.
5. **Q: Is the system clinically validated?**
   - **A:** No. All evaluation datasets were developer-written (`docs/expert-review-sheet.csv` awaits independent expert review), real-world photo OCR (>=50 photos) is pending, and no clinical or patient comprehension study has been performed.

## 5. Claims That MUST NOT Be Made
- Do **not** claim AllergyGuard guarantees food is safe to eat.
- Do **not** claim AllergyGuard trained a custom neural network or LLM.
- Do **not** claim 100% real-world accuracy (only `53/53` recall on 69 developer-written held-out scenario checks, 95% CI `0.932–1.000`).
- Do **not** claim real-world OCR accuracy is `0.000` CER (that was 25 synthetic generated images).
- Do **not** claim India's FSSAI regulatory list is officially verified (`status=unverified` in seed).
