# Gemini LLM Integration Implementation Report

**Date:** 2026-12-02  
**Project:** `C:\sem5\edi\AllergyGuard`

---

## 1. Features Implemented & Migrated

All Anthropic/Claude dependencies (`anthropic`, `ANTHROPIC_API_KEY`, `FALLBACK_BETA`, `claude-opus-5-5`) have been removed and replaced with a centralized, rate-limited **Google Gemini Developer API (free tier)** service (`GeminiService` in `backend/app/core/llm.py`) using `google-genai` and `gemini-2.5-flash`.

| Capability | Method / Endpoint | Status | Fallback When Unavailable |
| :--- | :--- | :--- | :--- |
| **Plain-Language Explanations** | `GeminiService.generate_explanation()` via `explain.py` | Implemented & Mock-Tested | Deterministic `template_explanation()` (`deterministic_template`) |
| **Packaged OCR Ingredient Interpretation** | `GeminiService.interpret_ocr_ingredients()` via `packaged/pipeline.py` | Implemented & Mock-Tested | Existing Tesseract OCR + RapidFuzz + ontology normalization |
| **Contextual Staff Questions** | `GeminiService.generate_staff_questions()` via `restaurant/fallback.py` | Implemented & Mock-Tested | Deterministic `staff_questions()` checklist |
| **Restaurant Recipe Draft Assistant** | `GeminiService.assist_recipe_draft()` via `POST /api/restaurants/{id}/menu/ai-assist` | Implemented & Mock-Tested | Deterministic `normalize_ingredients()` + `kb.match()` |
| **Packaged Product Vision** | `GeminiService.identify_product()` via `packaged/vision.py` | Implemented & Mock-Tested | Barcode + Open Food Facts + product name search |
| **Restaurant Dish Vision** | `GeminiService.identify_restaurant_dish()` via `restaurant/vision.py` | Implemented & Mock-Tested | Menu name matching & fallback questions |
| **Public Recipe Discovery** | `GeminiService.discover_public_recipe()` via `restaurant/fallback.py` | Implemented with `GoogleSearch` grounding | Returns `None` cleanly; `staff_questions()` still runs |

---

## 2. Exact Files Modified / Created

- **Backend:** `backend/requirements.txt`, `.env.example`, `render.yaml`, `backend/app/core/config.py`, `backend/app/core/llm.py`, `backend/app/engine/explain.py`, `backend/app/packaged/vision.py`, `backend/app/packaged/pipeline.py`, `backend/app/restaurant/vision.py`, `backend/app/restaurant/fallback.py`, `backend/app/api/routes/restaurants.py`, `backend/tests/test_gemini_llm.py`, `backend/tests/test_ai_ml_enhancements.py`.
- **Frontend:** `frontend/src/api/types.ts`, `frontend/src/components/ResultView.tsx`, `frontend/src/pages/customer/PackagedCheck.tsx`, `frontend/src/pages/dashboard/RecipeEditor.tsx`.
- **Docs:** `README.md`, `GEMINI_LLM_IMPLEMENTATION_REPORT.md`.

---

## 3. Gemini Model & Free-Tier Protections

- **Model:** `gemini-2.5-flash` (configured via `GEMINI_MODEL`).
- **Protections:**
  - Server-side `GEMINI_API_KEY` only (never exposed to `VITE_*` or frontend).
  - Sliding-window rate limiter (`gemini_rate_limit_per_minute=15`).
  - Input size cap (`gemini_max_input_chars=8000`) and request timeout (`gemini_timeout_seconds=15.0`).
  - Immediate fallback on `429` / `RESOURCE_EXHAUSTED` quota errors (no retry storm).
  - Pydantic schema validation on all structured outputs (`OcrInterpretation`, `StaffQuestionsOut`, `RecipeDraftAssist`, `ProductGuessOut`, `DishGuessOut`, `PublicRecipeOut`).
  - Deterministic safety invariants: `assess()`, `_decide()`, `SOURCE_POLICY`, and all 4 outcomes (`PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, `NOT_LISTED_IN_VERIFIED_RECORDS`) cannot be altered by Gemini.

---

## 4. API Key Setup Instructions

1. Generate a free Gemini API key at Google AI Studio (`https://aistudio.google.com/`).
2. Set in `.env`:
   ```env
   GEMINI_ENABLED=true
   GEMINI_API_KEY=your_gemini_api_key
   GEMINI_MODEL=gemini-2.5-flash
   GEMINI_TIMEOUT_SECONDS=15
   ```
3. Restart the backend. Without `GEMINI_API_KEY`, AllergyGuard runs 100% of core checks using deterministic fallbacks.

---

## 5. Verification & Known Limitations

- **Live Gemini API:** `GEMINI_API_KEY` was not set in the local environment (`GEMINI_KEY_SET=False`), so live HTTP calls to Google's servers were **not** executed; all Gemini behaviors, safety rejections, quota/timeout fallbacks, and invalid JSON handling were verified via automated mocked tests in `backend/tests/test_gemini_llm.py`.
- **Free-Tier Limitations:** Google's free tier enforces requests-per-minute and tokens-per-minute quotas (`429 RESOURCE_EXHAUSTED`), and `google_search` grounding availability may vary by region/account quota. AllergyGuard automatically falls back to deterministic behavior whenever limits are reached.
