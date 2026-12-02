# Automatic Ingredient Image Discovery — Implementation & Verification Report

**Date:** 2026-12-02  
**Project:** `C:\sem5\edi\AllergyGuard`

---

## 1. Architecture & Database Changes

- **Model (`backend/app/models/ingredient_image.py`) & Migration (`backend/migrations/versions/0006_ingredient_images.py`)**:
  - `IngredientImage` (`ingredient_images`) stores `normalized_name`, `display_name`, optional `concept_id` / `allergen_id`, `provider`, `source_url`, `source_page_url`, `image_title`, `creator`, `license_name`, `license_url`, `license_version`, `attribution`, `storage_path`, `mime_type`, `width`, `height`, `image_type`, `fallback_category`, `relevance_score`, `verification_status` (`DISCOVERED`, `VALIDATED`, `APPROVED`, `REJECTED`, `FAILED`, `FALLBACK`), `is_primary`, `is_fallback`, `error_message`, `last_verified_at`.
  - User-specific custom allergies (`CustomerCustomAllergy`) remain strictly separated from global `IngredientConcept` records.
- **Discovery Service (`backend/app/images/discovery.py`)**:
  - `normalize_ingredient_name()` normalizes aliases (`groundnuts` → `peanut`, `bengal gram` → `chickpea`, `kiwi fruit` → `kiwi`) without merging distinct allergen concepts (`peanut` vs `tree_nuts`).
  - `evaluate_relevance()` scores candidates (100-point rubric) and enforces `is_compatible_license()` as a mandatory gate.
  - Per-ingredient threading locks prevent duplicate concurrent discovery; background jobs run via `app.core.background.submit()`.
- **Security Validation (`backend/app/images/security.py`)**:
  - HTTPS-only + DNS/IP SSRF guard blocking private, loopback, link-local, and reserved IPs.
  - Streams up to `IMAGE_MAX_DOWNLOAD_SIZE_MB` (5 MB), enforces `Content-Type: image/*` (excluding SVG), verifies raster format via Pillow (`PNG`, `JPEG`, `WEBP`), checks `min(width, height) >= 64` and `MAX_PIXELS = 25_000_000`, and re-encodes to WebP with a safe UUID filename.
- **Botanical Fallback Stickers (`backend/app/images/stickers.py`)**:
  - 12 category SVG stickers (`fruits`, `vegetables`, `dairy`, `nuts`, `seeds`, `cereals`, `seafood`, `meat`, `legumes`, `spices`, `general`, `custom`) served via `/api/ingredient-images/fallback/{category}`.

---

## 2. Image Providers & Licensing Status

| Provider | Endpoint | License Policy | Implemented Status |
| :--- | :--- | :--- | :--- |
| **Openverse** | `https://api.openverse.org/v1/images/` | Filters `license_type=commercial,modification`; rejects `NC`/`ND`/unknown | Implemented (`OpenverseProvider`); tested via mocked responses |
| **Wikimedia Commons** | `https://commons.wikimedia.org/w/api.php` | Extracts `LicenseShortName` / `LicenseUrl`; accepts CC0/PD/CC-BY/CC-BY-SA only | Implemented (`WikimediaCommonsProvider`); tested via mocked responses |
| **Botanical Fallback** | `/api/ingredient-images/fallback/{category}` | Internal AllergyGuard SVG asset | Implemented & verified live |

*(Note: Live outbound HTTP calls to Openverse/Wikimedia were not executed in the offline test suite; providers were tested with mocked candidate payloads, and the fallback/caching/upload pipeline was verified end-to-end.)*

---

## 3. Configuration (`backend/app/core/config.py`)

- `IMAGE_DISCOVERY_ENABLED=true`
- `IMAGE_PROVIDER_PRIORITY=openverse,wikimedia`
- `IMAGE_DISCOVERY_TIMEOUT=10.0`
- `IMAGE_MAX_DOWNLOAD_SIZE_MB=5`
- `IMAGE_CACHE_ENABLED=true`
- `IMAGE_STORAGE_DIR=storage/ingredient_images`

---

## 4. Verification Results

- `python -m pytest --noconftest tests/test_ingredient_image_discovery.py -v`: **4/4 passed** (3.11s).
- `npm run build` (`tsc -b && vite build`): **Passed** (0 errors).
