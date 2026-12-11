# AllergyGuard Local AI & Vision Feasibility Report

**Date:** `2026-12-11`  
**Budget:** **₹0**

---

## 1. Detected Development Machine Hardware
- **CPU:** 12 logical cores (`os.cpu_count() == 12`)
- **System RAM:** `15.68 GiB` (`16,835,284,992` bytes)
- **Discrete GPU / VRAM:** **None detected** (`Win32_VideoController` returned no discrete GPU; CPU-only execution)

---

## 2. Candidate Local Vision Models Evaluated

| Model | License | Approx. Download / GGUF Size | RAM Requirement (CPU) | Structured JSON Reliability | Suitability on Host Hardware |
|---|---|---|---|---|---|
| **`HuggingFaceTB/SmolVLM2-2.2B-Instruct`** (existing optional profile) | Apache-2.0 | ~1.5–2.2 GB (Q4/Q8 GGUF) | ~3–4 GB RAM | Moderate | **Optional only** (`profiles: ["local-vision"]`). Too slow on CPU-only for default 5–8s target. |
| `HuggingFaceTB/SmolVLM2-500M-Video-Instruct` | Apache-2.0 | ~400–600 MB | ~1.5 GB RAM | Low–Moderate (weak JSON & small-font OCR) | Rejected: too weak on small nutrition/ingredient text. |
| `Qwen/Qwen2.5-VL-3B-Instruct` | Apache-2.0 / Qwen | ~2.5–3.5 GB | ~5–6 GB RAM | High | Rejected for CPU-only host: exceeds latency budget without GPU. |
| `microsoft/Florence-2-base` | MIT | ~460 MB | ~1.2 GB RAM | Task-prompted (non-chat JSON) | Rejected: requires custom wrapper instead of OpenAI-compatible `/v1/chat/completions`. |
| `vikhyatk/moondream2` | Apache-2.0 | ~1.8 GB | ~3–4 GB RAM | Moderate | Not selected: SmolVLM2-2.2B already supported in `llama.cpp` server. |

---

## 3. Selection & Deployment Decision
- **Default Configuration:** `VISION_PROVIDER=openrouter` (strictly `openrouter/free` / `:free`, 45 RPD cap) with selective escalation (`should_escalate_to_vision()`).
- **Local Vision Status:** `HuggingFaceTB/SmolVLM2-2.2B-Instruct` remains retained as an **optional** Docker profile (`docker compose --profile local-vision up -d local-vision`) via `LocalHttpVisionProvider` (`health_check()` + `/v1/chat/completions`), **disabled by default** so CPU-only hosts never incur multi-gigabyte downloads or >10s CPU inference stalls.
- **Safety Invariant:** Neither local vision nor OpenRouter vision can ever invent ingredients, infer complete recipes, or override the deterministic 4-outcome engine.
