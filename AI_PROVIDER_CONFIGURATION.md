# AllergyGuard AI Provider & Escalation Configuration

## 1. OpenRouter Free-Only Configuration (`backend/app/core/config.py`, `llm.py`)
- `LLM_PROVIDER=openrouter`
- `OPENROUTER_ENABLED=true`
- `OPENROUTER_MODEL=openrouter/free` (only `"openrouter/free"` or `":free"` models allowed when `OPENROUTER_FREE_ONLY=true`; paid models and `:online` plugins are rejected)
- `OPENROUTER_FREE_ONLY=true`
- `OPENROUTER_DAILY_LIMIT=45` (buffer below OpenRouter's 50 RPD free-tier cap; Redis-backed across workers via `ag:or_daily:YYYY-MM-DD`)
- `OPENROUTER_RATE_LIMIT_PER_MINUTE=15` (below OpenRouter's 20 RPM free-tier cap)
- **Per-task timeouts:** `4.0s` (explanation), `6.0s` (OCR interpretation), `12.0s` (vision/default)
- **Circuit breaker:** `OPENROUTER_BREAKER_THRESHOLD=3`, `OPENROUTER_BREAKER_COOLDOWN_SECONDS=60`

## 2. Optional Local Vision Configuration (`docker-compose.yml` `local-vision` profile)
- `VISION_PROVIDER=openrouter` (default) | `local_http` | `disabled`
- `LOCAL_VISION_SERVICE_URL=http://local-vision:8081`
- `LOCAL_VISION_MODEL=HuggingFaceTB/SmolVLM2-2.2B-Instruct`
- Startup: `docker compose --profile local-vision up -d local-vision`
- Health check: `LocalHttpVisionProvider.health_check()` probes `/health` and `/v1/models`.

## 3. Centralized AI Escalation & Diagnostics (`backend/app/core/ai_policy.py`)
- **OCR AI (`evaluate_ocr_ai_need`):** Skips AI when `SUFFICIENT_LABEL_EVIDENCE` (`found_heading=True`, complete, `ocr_confidence >= 0.30`), `MIXED_PRODUCTS_REJECTED`, `EXTERNAL_PROCESSING_NOT_PERMITTED`, `AI_BUDGET_EXHAUSTED`, or `OPENROUTER_UNAVAILABLE`.
- **Explanations (`evaluate_explanation_ai_need`):** Defaults to deterministic `template_explanation()` (`use_llm_explanations_by_default=false`, reason code `DETERMINISTIC_FALLBACK_USED`) for `<1ms` grounded explanations.
- **Diagnostics:** Every packaged analysis records `ai_diagnostics` with `correlation_id`, `task`, `triggered`, `reason_code`, `selected_provider`, `selected_model`, `remaining_daily_budget`, and `validation_status`.
