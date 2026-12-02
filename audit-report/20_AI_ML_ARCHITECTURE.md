# AllergyGuard AI/ML Architecture

```
Raw Input (Label Photo / Typed Ingredients / Restaurant Recipe)
   │
   ├──► [OCR Pipeline] (packaged/images.py + packaged/ocr.py)
   │       • EXIF transpose, blur/darkness/contrast check, skew correction
   │       • Tesseract (--psm 6) + mean word confidence
   │       • extract_ingredient_section() + clean_ocr_artifacts()
   │
   ├──► [Hybrid Ingredient NER] (engine/ner.py)
   │       • Extracts QUANTITY, ADDITIVE, DERIVATIVE, ALLERGEN_TERM, INGREDIENT
   │       • Exact character offsets, method, confidence, FoodOn / allergen hints
   │
   └──► [Multi-Stage Normalization] (engine/normalize.py)
           1. Clean & Spelling Normalization (exact / spelling)
           2. OCR Character Confusion Correction (ocr_correction, needs_confirmation=True)
           3. RapidFuzz Phrase/Word Matching (fuzzy)
           4. Exclusion Guard (kb._exclusions blocks look-alike traps)
           5. Semantic Matching (engine/semantic.py)
                ├─ Primary: sentence-transformers/all-MiniLM-L6-v2 (CPU, cached)
                └─ Fallback: NumPy TF-IDF word + char 3-5-gram cosine index
                └─ Safety Rule: Never proves absence; sets needs_confirmation=True
           │
           ▼
   [FoodOn Ontology & Knowledge Graph] (engine/knowledge.py)
     • Multi-hop BFS (MAX_DEPTH=6) over derived_from, is_a, contains_component, etc.
     • Distinguishes definite vs. possible certainty + AllergenParent hierarchy
           │
           ▼
   [Deterministic Safety Assessment Engine] (engine/assess.py)
     • Rules R1–R6 + Source Policy + Freshness + Conflict Detection
     • Outputs: PRESENT | POSSIBLE_CROSS_CONTACT | UNKNOWN | NOT_LISTED_IN_VERIFIED_RECORDS
     • AI/ML scores NEVER override deterministic outcomes
           │
           ▼
   [Explanation & Optional Claude RAG] (engine/explain.py)
     • Grounded on verified KB evidence + FoodOn refs (no unnecessary PII)
     • _FORBIDDEN safety regex + allergen-retention validation
     • Falls back to deterministic template when ANTHROPIC_API_KEY is absent/unavailable
```
