# 14 — Repository File Map

## Root & Configuration
- `README.md`, `SECURITY.md`, `.env.example`, `docker-compose.yml`, `render.yaml`, `.github/workflows/ci.yml`
- Root reports: `GEMINI_LLM_IMPLEMENTATION_REPORT.md`, `OPENROUTER_IMPLEMENTATION_REPORT.md`, `LLM_INTEGRATION_FEASIBILITY_AUDIT.md`, `PACKAGED_PIPELINE_OPTIMIZATION_REPORT.md`
- `audit-report/`: 52 historical audit/implementation markdown reports (`01_`–`51_`)
- `docs/`: 18 technical docs (`ARCHITECTURE.md`, `ALGORITHMS.md`, `DATASETS.md`, `EVALUATION.md`, `LIMITATIONS.md`, `RESEARCH_RESULTS.md`, `TEST_MATRIX.md`, `expert-review-sheet.csv`, `experiments/2026-10-31-final/`)
- `test-dataset/food-products/`: 8 sample product images

## Backend (`backend/app/`)
- `main.py`, `cli.py`
- `api/deps.py`: JWT auth, `CurrentCustomer`, `CurrentReviewer`, `CurrentAdmin`, `RestaurantAccess`
- `api/routes/` (19 modules): `account.py`, `admin.py`, `allergens.py`, `analyze.py`, `auth.py`, `community.py`, `community_sharing.py`, `feedback.py`, `history.py`, `indian_platform.py`, `ingredient_images.py`, `knowledge.py`, `packaged.py`, `profile.py`, `public.py`, `restaurant_analysis.py`, `restaurants.py`, `review.py`, `reviewer.py`
- `core/`: `background.py`, `cache.py`, `config.py`, `geo.py`, `limits.py`, `llm.py`, `observability.py`, `security.py`, `similarity.py`, `throttle.py`, `timing.py`
- `db/`: `base.py`, `init_db.py`, `migrate.py`, `session.py`, `upgrade.py`
- `engine/`: `ablation.py`, `assess.py`, `decision_matrix.py`, `explain.py`, `knowledge.py`, `ner.py`, `normalize.py`, `rules.py`, `semantic.py`, `service.py`, `text.py`, `types.py`
- `packaged/`: `barcode.py`, `identity.py`, `images.py`, `ocr.py`, `off.py`, `orchestrator.py`, `pipeline.py`, `snapshots.py`, `vision.py`
- `restaurant/`: `fallback.py`, `feedback.py`, `pipeline.py`, `recipes.py`, `vision.py`
- `sources/`: `base.py`, `label.py`, `open_food_facts.py`, `restaurant.py`, `web.py`
- `knowledge/`: `validation.py`, `workflow.py`
- `review/`: `queue.py`
- `community/`: `service.py`
- `realtime/`: `manager.py`
- `images/`: `discovery.py`, `providers.py`, `security.py`, `stickers.py`
- `services/`: `admin_audit.py`, `indian_platform.py`, `passport_pdf.py`, `users.py`
- `models/`: `allergen.py`, `common.py`, `community.py`, `evidence.py`, `feedback.py`, `indian_platform.py`, `ingredient_image.py`, `knowledge.py`, `restaurant.py`, `review.py`, `user.py`
- `schemas/`: `auth.py`, `restaurant.py`
- `seed/`: `allergen_data.py`, `concept_data.py`, `demo_extended.py`, `foodon_mappings.json`, `indian_seed.py`, `kb_regression.py`, `knowledge_seed.py`, `learning_data.py`, `regulatory_data.py`, `seed.py`, `spelling_data.py`
- `evaluation/` (18 files + `datasets/` + `heldout/`), `migrations/versions/` (`0001`–`0008`), `scripts/` (`map_foodon.py`, `photo_bench.py`), `tests/` (37 test files)

## Frontend (`frontend/`)
- `src/App.tsx`, `src/main.tsx`, `src/styles.css`, `src/styles/tokens.css`
- `src/api/`: `client.ts`, `sync.tsx`, `types.ts`
- `src/auth/AuthContext.tsx`, `src/i18n/`: `I18nContext.tsx`, `en.ts`, `hi.ts`, `mr.ts`
- `src/components/`: `AllergenPicker.tsx`, `Icons.tsx`, `Illustrations.tsx`, `IngredientImage.tsx`, `NotificationBell.tsx`, `PhotoPicker.tsx`, `ResultView.tsx`, `ReviewQueue.tsx`, `ui.tsx`, `useAllergens.ts`, `useLocation.ts`
- `src/pages/`: `Auth.tsx`, `customer/*` (8 files), `dashboard/*` (7 files), `indian/*` (5 files), `community/*` (2 files), `admin/*` (2 files), `reviewer/ReviewerDashboard.tsx`
- `e2e/`: `step_g.cjs`, `walkthrough.cjs`
