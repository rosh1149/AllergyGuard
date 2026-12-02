# 29 — Food-Allergy Domain & Safety Review

## 1. Core Safety Guarantees (Verified)
- **Four Fixed Outcomes Only:** `PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, `NOT_LISTED_IN_VERIFIED_RECORDS` (`app/engine/types.py`). No "safe" or "allergen-free" label is ever emitted.
- **Asymmetric Caution (`R1`–`R6`):**
  - Unknown/unidentified ingredients block `NOT_LISTED_IN_VERIFIED_RECORDS` (`B.no_eligible_source`).
  - Incomplete lists (`etc.`, unclosed brackets, missing `"Ingredients"` heading) block `NOT_LISTED_IN_VERIFIED_RECORDS`.
  - RapidFuzz / OCR-correction guesses may **add** an allergen warning, never clear an unknown word into "no known allergen".
  - LLMs (`explain.py`) cannot alter outcomes and are rejected by `_FORBIDDEN` regex if they emit `"safe to eat"`, `"allergen-free"`, `"no risk"`, or omit any user allergen.

## 2. Critical Food-Safety Risks & Examiner Challenges

### Risk 1 (P0 / Inherent OCR Limitation): Silent OCR Omission Can Produce `NOT_LISTED_IN_VERIFIED_RECORDS`
- **Scenario:** A user photographs a curved/glare-heavy label. Tesseract reads `"Ingredients: Sugar, Water, Salt"` with `confidence >= 0.6` and finds the `"Ingredients"` heading, **completely skipping** the last line `"Milk solids"` due to crop or glare.
- **Actual Engine Behavior:** `found_heading=True`, `confidence >= 0.6`, `unresolved=[]`, `incomplete=[]` → engine returns **`NOT_LISTED_IN_VERIFIED_RECORDS`**!
- **Why It Matters:** Software cannot detect text that OCR never saw at all. While the UI states *"Not listed in verified records — this is not a guarantee"*, a user may still be falsely reassured if they do not inspect the extracted `ingredients_text`!
- **Recommendation:** Require explicit user confirmation/inspection of OCR-extracted text on `/check/packaged` (editable OCR preview) before treating OCR as complete, and collect 50+ real label photos for `ocr_eval.py`.

### Risk 2 (P1): Manual / Comparison Text Input Treated as `complete=True, confidence=1.0`
- **Scenario:** In `POST /api/indian/comparisons` (`indian_platform.py`) and `POST /api/analyze/text`, a user types a partial list `"rice, salt"` (forgetting to type `"etc."` or `"milk"`). Because `LabelTextAdapter` sets `complete=True, confidence=1.0`, the engine returns `NOT_LISTED_IN_VERIFIED_RECORDS`.
- **Recommendation:** Make the UI disclaimer on typed/comparison results even more explicit that `NOT_LISTED` only reflects *what was typed*.

### Risk 3 (P1): Unverified Typical Recipes vs. Live Restaurant Reality
- **Handled Well:** `/explore/dishes` (`IndianDish`) explicitly displays `disclaimerTypicalRecipe` (*"Typical recipe reference only. A restaurant's actual ingredients and cross-contact practices may differ"*), and `IndianDish` records are **never** fed into `assess()` as verified restaurant evidence.

### Risk 4 (P1): `CommunityReportIn.consent_accepted` Defaults to `True`
- **Location:** `backend/app/api/routes/community.py:108` (`consent_accepted: bool = True`).
- **Issue:** If a client omits `consent_accepted`, Pydantic defaults it to `True`, bypassing explicit consent validation for public community reports.

### Risk 5: Limitations That Software Tests Alone Cannot Resolve
1. **Real-world OCR accuracy:** `ocr_eval.py` has only been tested on synthetic generated images, not 50+ real photographs under glare, foil crinkles, and curved cans.
2. **Expert domain validation:** 255 rows in `docs/expert-review-sheet.csv` and all 59 Indian ingredient/dish seed rows await clinical/dietitian review.
3. **Kitchen cross-contact compliance:** Software can record `cross_contact_reviewed`, but cannot verify physical kitchen hygiene.
