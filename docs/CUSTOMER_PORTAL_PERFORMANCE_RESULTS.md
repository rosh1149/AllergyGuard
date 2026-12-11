# AllergyGuard — Customer Portal Performance Results

## 1. Key Latency Improvements
- **Deterministic Explanation Default (`analyze_for_user`):** Setting `use_llm=None` to respect `use_llm_explanations_by_default=False` removed blocking OpenRouter explanation calls from `/api/analyze/text` and `/api/analyze/restaurant`, keeping explanation generation `<1ms` (`explanation_source: "template"`).
- **Measured Packaged Food HTTP Latency (previous benchmark on live Docker stack):** `0.90s–1.20s` warm (`3.04s` cold; `1.61s` mixed-3-product rejection).
- **Measured Browser E2E Restaurant Check (`Check any dish` with SearXNG/OpenRouter fallback active):** `10.39s` when unregistered dish triggers external public-recipe lookup; `<15ms` engine duration when deterministic/local sources are used (observed `duration_ms: 5` in `test_restaurant_pipeline.py`).
