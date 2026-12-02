# AllergyGuard Ingredient Image Discovery — Existing Architecture Audit (Phase 1)

**Date:** 2026-12-02  
**Repository:** `C:\sem5\edi\AllergyGuard`

---

## 1. Existing Models & Reusable Infrastructure

- **Allergens & Concepts:** `Allergen`, `AllergenTerm` (`models/allergen.py`), `IngredientConcept`, `ConceptAlias` (`models/knowledge.py`), `IndianIngredient` (`models/indian_platform.py`).
- **User Allergy Profiles:** `CustomerAllergy`, `CustomerCustomAllergy` (`models/user.py`), managed via `set_allergy_profile()` in `backend/app/services/users.py` and `PUT /api/me/allergy-profile` (`backend/app/api/routes/profile.py`).
- **Background Jobs:** `backend/app/core/background.py` provides `submit(name, job)` with a `ThreadPoolExecutor` and `BACKGROUND_INLINE=true` mode for deterministic testing.
- **Image Validation:** `Pillow` (`PIL.Image`) is already installed in `backend/requirements.txt` and used in `backend/app/packaged/images.py`.
- **Frontend Assets & Components:** `frontend/public/images/` contains botanical/editorial assets (`botanical-header-pattern.svg`, `auth-botanical.jpg`, etc.). `AllergenPicker.tsx` renders standard allergen checkboxes and custom allergy chips, while `Profile.tsx` saves via `PUT /api/me/allergy-profile`.

---

## 2. Gaps & Integration Plan

1. **No Ingredient Image Storage or Model:** No `ingredient_images` table or local cached image directory exists.
   - **Plan:** Add `IngredientImage` model (`backend/app/models/ingredient_image.py`) + Alembic migration `0006_ingredient_images.py` (linking optionally to `ingredient_concepts.id` or `allergens.id` and keyed by `normalized_name` so user-specific custom allergies never pollute the global `ingredient_concepts` table).
2. **No Provider Discovery / Security Validation / Licensing Metadata:**
   - **Plan:** Implement `IngredientImageProvider` abstraction with `OpenverseProvider` (`api.openverse.org/v1`) and `WikimediaCommonsProvider` (`commons.wikimedia.org/w/api.php`), strict SSRF host allowlist, Pillow decode + re-encode validation (PNG/JPEG/WebP only), mandatory compatible license check, and local persistent cache (`backend/storage/ingredient_images/`).
3. **No Botanical Fallback Sticker Library:**
   - **Plan:** Create 12 consistent botanical SVG fallback stickers (fruits, vegetables, dairy, nuts, seeds, cereals/grains, seafood, meat, legumes, spices, general food, custom/unknown) served via `/api/ingredient-images/fallback/{category}`.
4. **Non-blocking Profile & Admin Integration:**
   - Trigger `background.submit(...)` from `PUT /api/me/allergy-profile` for any newly added custom allergy, and add `/api/ingredient-images/*` + `/api/admin/ingredient-images/*` endpoints + reusable `<IngredientImage />` component.
