# 04 — AI, ML, NLP, and Algorithms Audit

## 1. Component Classification Matrix
AllergyGuard is a **hybrid deterministic-first system**. Deterministic rules, ontology traversal, and string matching form the authoritative core; pretrained embeddings and external LLMs are strictly advisory or guarded. **No neural network or ML model was trained from scratch for AllergyGuard.**

| Component | File(s) | Classification | Library / Model / Provider | Authoritative for Outcomes? |
|---|---|---|---|---|
| Allergen Assessment & Rules `R1–R6` | `engine/assess.py`, `engine/rules.py` | Deterministic rule-based algorithm | Pure Python | **Yes (100% authoritative)** |
| Evidence Fusion & Conflict Detection | `engine/assess.py` | Deterministic set/threshold logic | Pure Python (`LIST_MISMATCH_THRESHOLD = 0.5`) | **Yes** |
| Knowledge Graph & FoodOn Traversal | `engine/knowledge.py`, `seed/concept_data.py` | Ontology / knowledge-graph reasoning | Pure Python BFS/DFS (`MAX_DEPTH = 6`) | **Yes** |
| Text Cleaning & Compound Parsing | `engine/normalize.py`, `engine/text.py` | Deterministic rule-based NLP | Regex + bracket stack parser | **Yes** |
| OCR Error Correction | `engine/normalize.py` (`ocr_correct`) | Deterministic confusion-table search | 18-pair confusion table (`OCR_CONFUSIONS`) | Adds cautious finding only (`needs_confirmation=True`) |
| Fuzzy Ingredient Matching | `engine/normalize.py` (`fuzzy_candidates`) | String similarity algorithm | `rapidfuzz.fuzz.ratio` | Adds cautious finding only (`needs_confirmation=True`) |
| Hybrid Ingredient NER | `engine/ner.py` (`extract_entities`) | Rule-based + Lexicon + Ontology NER | Regex + `KnowledgeBase` lookup | Metadata / entity offsets (`ExtractedEntity`) |
| Semantic Ingredient Matching | `engine/semantic.py` (`SemanticIndex`) | Pretrained Deep Learning (optional) + Statistical NLP fallback | `sentence-transformers/all-MiniLM-L6-v2` (384-d) or NumPy TF-IDF n-gram | Adds cautious finding only (`needs_confirmation=True`) |
| Optical Character Recognition | `packaged/ocr.py` (`run_ocr`) | External OCR engine | Tesseract (`pytesseract`, `--psm 6`) | Label evidence (subject to confidence >= 0.6) |
| Barcode Decoding | `packaged/barcode.py` (`scan_image_barcodes`) | Computer vision / symbology decoder | `zxing-cpp` + GTIN check-digit math | Yes (physical barcode only) |
| Product & Dish Name Similarity | `core/similarity.py` (`name_similarity`) | String similarity algorithm | `max(Jaccard token overlap, SequenceMatcher ratio)` | Identity confidence scoring |
| Explanation Rewriting | `engine/explain.py`, `core/llm.py` | External LLM API (guarded) | OpenRouter (`openrouter/free` default) | **No** (validated & rejected if unsafe) |
| Packaged / Dish Vision | `packaged/vision.py`, `restaurant/vision.py`, `core/llm.py` | External Multimodal LLM / Local VLM HTTP | OpenRouter Vision or `local_http` (`SmolVLM2-2.2B-Instruct`) | **No** (advisory identity guess only) |
| OCR AI Interpretation, Recipe Assist, Staff Questions, Public Recipe Discovery | `core/llm.py`, `packaged/pipeline.py`, `restaurant/fallback.py`, `routes/restaurants.py` | External LLM API (with Pydantic validation) | OpenRouter (`openrouter/free`) + optional Brave Search | **No** (never alters outcomes or verified records) |

## 2. Detailed Algorithm Specifications

### 2.1 Multi-Stage Ingredient Normalization (`backend/app/engine/normalize.py`)
1. **Cleaning (`clean`)**: Unicode NFKC normalization, lowercase, strip `Ingredients:`/`Zutaten:`/`Ingrédients:` prefixes, remove trademark/noise symbols, remove percentages (`\d+%`), normalize `E 322` / `e-322` -> `e322`.
2. **Compound & Header Parsing (`parse_ingredients`)**: Splits on `,` / `;` / `. ` / ` and/or ` outside brackets `()[]{}`. Splits `head (inner)` and `class: inner`. Detects incomplete lists (`OPEN_ENDED_NOTE` for `etc`, `others`, `UNCLOSED_NOTE`, `EMPTY_NOTE`).
3. **OCR Correction (`ocr_correct`, `ocr=True` only)**: Applies 1-edit (and for words >= 5 chars, 2-edit) substitutions from `OCR_CONFUSIONS` (e.g., `l<->i`, `rn<->m`, `cl<->d`, `vv<->w`, `0->o`, `5->s`, `q<->g`). Accepted **only** when **exactly one** variant matches a known KB word (`confidence = 0.85`, `needs_confirmation = True`).
4. **Spelling (`apply_spelling`)**: Applies 68 curated spelling variants from `app/seed/spelling_data.py` (`confidence = 0.98`).
5. **Exact Synonym/Concept Lookup (`kb.resolve_item`)**: Longest non-overlapping alias match + allergen term match minus look-alike exclusions (`confidence = 1.0`).
6. **Fuzzy Matching (`fuzzy_candidates`)**: Uses `rapidfuzz.fuzz.ratio` against known phrases/words (`fuzzy_phrase_threshold = 90.0`, `fuzzy_word_threshold = 88.0`, `fuzzy_min_length = 5`, `fuzzy_margin = 3.0`).
7. **Semantic Matching (`SemanticIndex.query`)**: Queries dense embeddings or TF-IDF n-gram vectors (`semantic_threshold = 0.62`, `semantic_candidate_threshold = 0.25`, `semantic_margin = 0.03`).
8. **Asymmetric Safety Rule for Guesses (Stages 2, 6, 7)**: An inferred match (OCR correction, fuzzy, or semantic) is accepted **only if it links to an allergen** (cautious direction). If it points to a harmless ingredient, the item stays `unresolved` (`method="none"`) and the guess is stored only in `suggestion` / `candidates`.

### 2.2 Semantic Matching Math (`backend/app/engine/semantic.py`)
- **Primary Backend (`_SentenceTransformerEncoder`)**: Encodes all KB aliases and allergen synonyms using `sentence-transformers/all-MiniLM-L6-v2` on CPU with L2-normalized 384-d embeddings. Note: During this audit, `sentence-transformers` **was** installed and loaded weights (103 tensors) during `python -m app.evaluation`.
- **Fallback Backend (`_TfidfNgramEncoder`)**: Pure NumPy vectorizer extracting:
  - Whole words (`w:<word>`, weighted 2x)
  - Word bigrams (`bg:<w1>_<w2>`)
  - Padded character 3-, 4-, and 5-grams (`c3:`, `c4:`, `c5:`)
  - Sublinear TF-IDF weighting: $(1 + \ln(\text{tf})) \cdot \left(\ln\frac{1+N}{1+\text{df}} + 1\right)$, L2-normalized.
  - Cosine similarity = dot product `self.matrix @ q_vec[0]`.

### 2.3 Ontology & Concept Graph Traversal (`backend/app/engine/knowledge.py`)
- Directed graph over 209 `IngredientConcept` nodes and 173 `ConceptRelation` edges (`derived_from`, `is_source_of` inverted to `derived_from`, `is_a`, `contains_component`, `contains_protein` inverted to `protein_of`, `is_regulated_as`, `associated_with_allergen`).
- Multi-source proteins (e.g., `gluten` from `wheat`, `barley`, `rye`) are automatically downgraded to `certainty = "possible"`.
- Breadth/depth traversal up to `MAX_DEPTH = 6` computes `AllergenPath` chains with `certainty = "definite"` iff every edge on the path is `definite` and verified (`KnowledgeStatus` != `unverified`).
- **Homonyms** (`HOMONYMS`, e.g., `curd`): All meanings are preserved; allergens from any meaning are reported.
- **Allergen Hierarchy**: `wheat` -> `gluten` (`AllergenParent`). Child implies parent; parent without specific child leaves child as `possible`.

### 2.4 Hybrid Ingredient NER (`backend/app/engine/ner.py`)
Extracts non-overlapping character-offset spans (`IngredientEntity`) in 5 passes:
1. `QUANTITY`: Regex for percentages and weights (`\d+%`, `g`, `kg`, `mg`, `ml`, `oz`, `lb`).
2. `ADDITIVE`: Regex for `E`/`INS` codes (`e322`), resolved against `KnowledgeBase` for `concept_slug` & `foodon_id`.
3. `DERIVATIVE`: Regex for known milk/soy/wheat/peanut/nut/egg derivatives + `_infer_derivative_allergen()`.
4. `ALLERGEN_TERM` / `INGREDIENT` (via `KnowledgeBase` lexicon longest-match).
5. `INGREDIENT`: Remaining comma/semicolon-delimited segments.

### 2.5 Evidence Fusion & Decision Engine (`backend/app/engine/assess.py`, `rules.py`)
- **Identity & Source Thresholds**: `MIN_IDENTITY_CONFIDENCE = 0.7`, `MIN_SOURCE_CONFIDENCE = 0.6`, `LIST_MISMATCH_THRESHOLD = 0.5` (Jaccard concept-key overlap below 0.5 triggers `ingredient_difference` conflict and blocks absence).
- **Freshness**: `restaurant_record_max_age_days = 365`, `product_record_max_age_days = 1095`.
- **Decision Order (`_decide`)**: `R1` (`PRESENT`) > `R2` (`POSSIBLE_CROSS_CONTACT`) > `R3` (`UNKNOWN`: unverified/possible) > `R4` (`UNKNOWN`: free-from claim only) > `R5` (`NOT_LISTED_IN_VERIFIED_RECORDS`) > `R6` (`UNKNOWN`: fallback).

## 3. LLM Provider Reconciliation (Anthropic -> Gemini -> OpenRouter)
Historical documentation and root reports reference three different LLM providers. Verified current state in `backend/app/core/llm.py` and `backend/app/core/config.py`:

| Provider | Current Status | Evidence |
|---|---|---|
| **Anthropic Claude** (`claude-opus-5-5`, `ANTHROPIC_API_KEY`) | **DEPRECATED_OR_REPLACED** (removed from code & `requirements.txt`; stale mention remains in `README.md:122-125` and `docs/ARCHITECTURE.md:30,128`) | `0` matches in `backend/app/` |
| **Google Gemini** (`google-genai`, `gemini-2.5-flash`, `GEMINI_API_KEY`) | **DEPRECATED_OR_REPLACED** (migrated to OpenRouter on `2026-12-02` per `OPENROUTER_IMPLEMENTATION_REPORT.md`) | `0` matches in non-markdown code |
| **OpenRouter** (`OpenRouterService` in `backend/app/core/llm.py`) | **CURRENTLY IMPLEMENTED** (default `llm_provider="openrouter"`, `openrouter_model="openrouter/free"`, `openrouter_enabled=True`) | `backend/app/core/llm.py`, `config.py`, `.env.example`, `render.yaml` |

### OpenRouter Capabilities & Fallback Behavior
`OpenRouterService` exposes 7 methods, all guarded by `is_available()` (requires `openrouter_api_key`), a sliding-window rate limiter (`15 req/min`), input cap (`8000 chars`), `20s` timeout, immediate fallback on HTTP `401/403/404/408/413/429`, and Pydantic schema validation:
1. `generate_explanation()` -> Fallback: `template_explanation()`. Guarded by `_acceptable()` regex (`_FORBIDDEN`) and allergen-mention check.
2. `interpret_ocr_ingredients()` -> Fallback: `None` (Tesseract + deterministic normalizer).
3. `generate_staff_questions()` -> Fallback: deterministic `staff_questions()`.
4. `assist_recipe_draft()` -> Fallback: deterministic `normalize_ingredients()` + `kb.match()`.
5. `identify_product()` -> Fallback: `None` (barcode + OFF + name search).
6. `identify_restaurant_dish()` -> Fallback: `None` (fuzzy menu name matching).
7. `discover_public_recipe()` -> Uses `app.sources.web.search_provider()` (Brave Search if configured); returns `None` cleanly if unconfigured or no URLs found.
