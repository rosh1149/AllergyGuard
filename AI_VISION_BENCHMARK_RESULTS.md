# AllergyGuard AI & Vision Benchmark Results

**Date:** `2026-12-11`  
**Environment:** Live Docker Compose stack (`allergyguard-backend-1` + `allergyguard-db-1` Postgres 16 + `allergyguard-redis-1` Redis 7 + `allergyguard-searxng-1` + Tesseract `5.5.0`) on Windows 12-core / 15.68 GiB RAM host.

---

## 1. Live HTTP Packaged-Food End-to-End Benchmarks (`POST /api/analyze/packaged`)

| Scenario / Input | Before Optimization (OpenRouter Sync Explanation + Unfiltered OCR Queries) | After Optimization (Centralized AI Policy + Deterministic Default Explanation + Noise-Filtered OCR) | Outcomes Verified |
|---|---|---|---|
| **Strawberry Milk Drink (`07_strawberry_milk_drink.jpg`, cold)** | `19.25 s` (`19,248 ms`) | **`3.04 s`** (`3,038 ms`) | `milk=PRESENT`, `gluten=UNKNOWN` (no false gluten from Natural Flavour) |
| **Strawberry Milk Drink (`07`, warm #1 / #2)** | `13.00 s` – `20.61 s` | **`0.90 s` – `1.02 s`** | `milk=PRESENT`, `gluten=UNKNOWN` |
| **Same-Product Multi-Image (`07` + `07`)** | `14.27 s` | **`0.90 s`** (`903.5 ms`) | `milk=PRESENT`, `gluten=UNKNOWN` |
| **Instant Soup Mix (`05_creamy_instant_soup_mix.jpg`)** | `21.21 s` | **`0.97 s`** (`974.3 ms`) | `milk=PRESENT`, `contains=['Milk']` |
| **Roasted Sesame Crackers (`06_roasted_sesame_crackers.jpg`)** | `8.32 s` – `52.05 s` | **`1.20 s`** (`1,201 ms`) | `sesame=PRESENT`, `wheat=PRESENT`, `gluten=PRESENT` |
| **Mixed-Product Upload (`05` + `06` + `07`)** | `5.90 s` (after `Conflict` fix) | **`1.61 s`** (`1,613 ms`) | `MIXED_PRODUCTS` rejected, all `UNKNOWN`, excluded from history |

---

## 2. Per-Stage Breakdown (Warm Single-Image `07_strawberry_milk_drink.jpg`)
- `barcode`: `69 ms` (skipped — no barcode)
- `ocr` (Tesseract `5.5.0`): `635 ms`
- `image_recognition`: `1 ms` (skipped when clear label/product flow)
- `external_pages` (SearXNG cached): `157 ms`
- `normalization + concept_mapping + fusion + decision + explanation`: `3 ms`
- **Total HTTP round-trip:** **`902.9 ms`** (`0.90 s`)

---

## 3. OCR Evaluation Configurations Comparison
| Configuration | Dataset | Mean CER | Mean WER | Allergen Recall | False Negatives | Mean Latency | Status |
|---|---|---|---|---|---|---|---|
| **Tesseract 5.5.0 + Deterministic Pipeline** | 25 synthetic controlled images | `0.000` | `0.000` | `1.000` | `0` | `330.8 ms` (`P95 489.5 ms`) | Executed in `test-runner` |
| **Tesseract 5.5.0 + Deterministic Pipeline** | 8 provisional Open Food Facts photos (`data/ocr-real/`) | `3.603` | `4.467` | `0.222` | `24` (`0` FP) | `525.0 ms` (`P95 785.8 ms`) | Executed in `test-runner` (low-res/cropped uploads; unverified online text) |
| **Local SmolVLM2 (`local-vision` Docker profile)** | — | — | — | — | — | — | **Blocked by hardware** (CPU-only host, no discrete GPU; optional profile only) |
