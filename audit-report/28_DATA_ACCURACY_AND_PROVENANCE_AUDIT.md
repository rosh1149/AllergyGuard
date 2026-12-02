# 28 — Data Accuracy, Data Integrity, and Data Provenance Audit

## 1. Data Source Inventory & Verification

| Data Domain | Origin | Storage | Independent Verification? | Key Quality / Provenance Gap |
|---|---|---|---|---|
| **Core Allergens (15)** (`allergens`, `allergen_terms`) | Seeded (`app/seed/allergen_data.py`) + Admin proposals (`knowledge_proposals`) | PostgreSQL | EU/US modeled from regulations; **India (`IN`) FSSAI list explicitly marked `unverified`** | Gazette text for India FSSAI 2020 not yet verified line-by-line |
| **Ingredient Concepts & Relations (184 concepts, 130+ relations)** | Seeded (`concept_data.py`), 93 FoodOn IDs (`foodon_mappings.json` @ `cd73540`) | PostgreSQL | **Single developer annotator**; `docs/expert-review-sheet.csv` (255 rows) has **0 external verdicts** | No clinical/food-scientist sign-off yet |
| **Indian Ingredients (28) & Regional Dishes (31)** | Seeded (`app/seed/indian_seed.py`) | PostgreSQL (`indian_ingredients`, `indian_dishes`) | **Self-authored** (`AllergyGuard curated Indian culinary & allergen reference (expert review pending)`) | `last_reviewed_at` is `NULL` for all 59 seeded rows; `sources` are generic labels rather than primary IFCT/FSSAI citations |
| **Packaged Products** | Live Open Food Facts API + `product_snapshots` + optional Manufacturer/Brave | External + PostgreSQL | Community-contributed (OFF); manufacturer domains require admin approval | OFF entries are crowdsourced and may be outdated or incomplete; freshness limit is 1095 days (3 years) |
| **Restaurant Menus & Recipes** | Demo seed (`Spice Route Kitchen`) + Restaurant staff (`menu_items`, `recipe_versions`) | PostgreSQL | Staff-verified (`verification_status`) or unverified | Restaurant self-attestation; freshness limit 365 days; no automated third-party audit |
| **Community Corrections** (`community_corrections`) | Authenticated user submissions | PostgreSQL | Admin approval required (`pending` → `approved`/`rejected`) | **DEFECT FOUND:** `admin_decide_correction()` (`indian_platform.py`) marks `status="approved"` and audits, but **never applies** the approved change to `indian_ingredients` or `indian_dishes` |
| **Community Reports** (`community_reports`, `0005`) | Customer experience submissions | PostgreSQL | Moderation workflow (`community.py`) | **DEPLOYMENT GAP:** Running `allergyguard-backend-1` is still at Alembic `0004`; `0005` tables not yet migrated in live container (`/api/community/discovery` returns `404`) |
| **Admin & Restaurant Analytics** | Aggregated from `assessments` & `community_reports` | PostgreSQL (real queries, no hardcoded charts) | Deterministic SQL aggregation | Accurate to stored rows; reflects demo/test traffic until production use |
| **Past Checks** (`assessments`) | Persisted per analysis (no photos) | PostgreSQL | Immutable JSON snapshot + dynamic `outdated` flag | Preserves historical evidence accurately (`knowledge_version`, `recipe_version_id`, `product_snapshot_id`) |

## 2. Data Provenance & Freshness Findings
1. **Strong Engine Provenance:** Every `AnalysisResult` records `knowledge_version`, `source_reference`, `source_verification`, `source_as_of`, `relationship_path`, `foodon_id`, and `rules` (`R1`–`R6`).
2. **Weak Seed Provenance on 3.0 Tables:** `indian_ingredients` and `indian_dishes` have `last_reviewed_at = NULL` and generic source strings (`SRC_CULINARY`). An examiner will ask *who* verified that *Misal Pav* or *Sambar Powder* contains a specific allergen.
3. **Recipe Version Concurrency Gap (`restaurants.py` vs `community.py`):** `community.py` supports optimistic concurrency (`expected_version`), whereas `restaurants.py::create_version` (`POST /api/restaurants/{id}/menu/{item_id}/versions`) does **not** check `expected_version` — two managers saving simultaneously can race `is_current`.
4. **Data Freshness:** `product_record_max_age_days` defaults to `1095` days (3 years) and `restaurant_record_max_age_days` to `365` days. Stale records still flag `PRESENT` but cannot support `NOT_LISTED_IN_VERIFIED_RECORDS`.

## 3. Data Quality Scorecard (Not a Safety Certification)

| Dimension | Score | Evidence & Limitations |
|---|---|---|
| **Accuracy** | **Moderate-High (Engine) / Unverified (Indian Seed)** | Engine benchmark passes `52/52`; Indian culinary seed & FSSAI list lack independent expert sign-off |
| **Completeness** | **Moderate** | 184 concepts + 28 Indian ingredients + 31 dishes; real-world long-tail packaged ingredients remain `unresolved` (handled safely as `UNKNOWN`) |
| **Provenance** | **High (Engine) / Partial (3.0 Seed)** | Engine findings trace concept→relation→source; 3.0 seed rows lack `last_reviewed_at` & primary citation URLs |
| **Freshness** | **High (Engine) / N/A (Seed)** | Recipe `effective_from`, `product_snapshots` hash diffing, and `outdated` assessment flags implemented |
| **Consistency** | **High** | Single `assess()` engine shared across text, packaged, restaurant, and comparison; foreign keys & unique constraints enforced |
| **Validation** | **High** | Graph cycle/type/direction rules (`validation.py`), Pydantic bounds, and GTIN barcode check-digit validation |
