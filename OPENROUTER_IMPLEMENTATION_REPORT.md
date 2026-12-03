# OpenRouter API Migration Report

## Summary

AllergyGuard's optional AI layer has been migrated from Google Gemini (`google-genai` / `GEMINI_*`) to **OpenRouter** (`https://openrouter.ai/api/v1/chat/completions`) using `httpx`. All deterministic allergen assessment, evidence trust policies (`SOURCE_POLICY`), ontology reasoning, and the 4 safety outcomes remain unchanged and authoritative.

## Files Modified

- `backend/app/core/config.py`: Replaced `gemini_*` settings with `llm_provider`, `openrouter_enabled`, `openrouter_api_key`, `openrouter_base_url`, `openrouter_model` (default `openrouter/free`), `openrouter_vision_model`, `openrouter_timeout_seconds`, `openrouter_max_input_chars`, `openrouter_rate_limit_per_minute`, `openrouter_site_url`, and `openrouter_app_name`.
- `backend/app/core/llm.py`: Replaced `GeminiService` with `OpenRouterService` (`llm_service = OpenRouterService()`), retaining all 7 domain methods (`generate_explanation`, `interpret_ocr_ingredients`, `generate_staff_questions`, `assist_recipe_draft`, `identify_product`, `identify_restaurant_dish`, `discover_public_recipe`) with:
  - OpenAI-compatible `POST /chat/completions` requests via `httpx`
  - Structured JSON output (`response_format={"type": "json_object"}`) with automatic retry without `response_format` on HTTP `400`/`422`, markdown-fence JSON extraction (`_extract_json_block`), and Pydantic validation
  - Multimodal `image_url` base64 support routed to `OPENROUTER_VISION_MODEL` (falling back to `OPENROUTER_MODEL` when unset)
  - Optional Brave Search integration (`app.sources.web.search_provider()`) for `discover_public_recipe()` without fabricating external URLs when search is unconfigured
  - Explicit non-retryable handling for HTTP `401`, `403`, `404`, `408`, `413`, `429`, single retry on `5xx`/network errors, sliding-window rate limiting, and zero secret logging
- `backend/app/engine/explain.py`: Updated grounding mode from `gemini_rag` to `openrouter_rag`.
- `backend/app/api/routes/restaurants.py`: Updated `/menu/ai-assist` response source from `"gemini"` to `"openrouter"`.
- `backend/app/packaged/vision.py`, `backend/app/restaurant/vision.py`, `backend/app/restaurant/fallback.py`: Updated docstrings/comments to reference OpenRouter.
- `backend/requirements.txt`: Removed `google-genai>=1.0.0` (uses existing `httpx==0.28.1`).
- `.env.example`, `render.yaml`, `README.md`: Updated environment variable templates and documentation for OpenRouter.
- `frontend/src/components/ResultView.tsx`, `frontend/src/pages/dashboard/RecipeEditor.tsx`: Updated grounding/source labels to `OpenRouter AI`.
- `backend/tests/test_openrouter_llm.py` (replaces `backend/tests/test_gemini_llm.py`) and `backend/tests/test_ai_ml_enhancements.py`: Added OpenRouter unit/mock tests covering HTTP 401/403/404/429/500, timeouts, `response_format` fallback, fenced JSON extraction, multimodal vision payloads, safety-claim filtering, and deterministic fallbacks.

## Verification Results

- `git grep -n -i -E "gemini|google-genai|google\.generativeai" -- ":!*.md" ":!*.json" ":!package-lock.json"`: **0 matches** (exit code 1).
- `python -m pytest tests\test_openrouter_llm.py tests\test_ai_ml_enhancements.py -q` (from `backend/`): **13 passed, 1 warning in 11.54s**.
- `python -m app.evaluation` (from `backend/`): **Release gate PASSED: 52/52 checks passed.**
- `npm run build` (`tsc -b && vite build` from `frontend/`): **0 errors, built in 1.81s.**
- Full suite (`python -m pytest backend\tests --noconftest -q`): **342 passed, 4 skipped, 138 errors, 6 failed** (errors require `conftest.py` + PostgreSQL `allergyguard_test` on `localhost:5432`, which was offline on this Windows host; 6 failures are Linux font path `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf` checks on Windows).
- Live OpenRouter API calls were **not** executed in this environment because no `OPENROUTER_API_KEY` was configured in `.env`.

## Local Live Testing

1. Add `OPENROUTER_API_KEY=sk-or-v1-...` (and optionally `OPENROUTER_VISION_MODEL`) to your local `.env`.
2. Start PostgreSQL / Docker Compose (`docker compose up --build`) or run the backend (`uvicorn app.main:app --reload` from `backend/`) and frontend (`npm run dev` from `frontend/`).
3. Test `POST /api/analyze/text` (explanation grounding `openrouter_rag`), `POST /api/restaurants/menu/ai-assist` (`source: "openrouter"`), and packaged/restaurant photo endpoints.
