# 05 — Feature-by-Feature End-to-End Dry Runs

All dry runs below were executed live on **2026-12-01** against the running Docker stack (`http://localhost:8000/api` backed by PostgreSQL 16 and `allergyguard-frontend-1` on `http://localhost:8080`).

## Dry Run 1: Customer Login & Allergy Profile Load
- **Feature:** Authentication & Allergy Profile Retrieval
- **Trigger:** `POST /api/auth/login` (`customer@demo.allergyguard.app`), followed by `GET /api/me/allergy-profile`
- **Backend Path:** `routes/auth.py::login` → `throttle.locked_for()` → `verify_password()` (bcrypt) → `create_access_token()` (HS256) → `routes/profile.py::get_profile`
- **Database:** Queries `users`, `customer_allergies`, `customer_custom_allergies`
- **Actual Result:** `200 OK` (289 ms). JWT returned with `role="customer"`. Profile returned 6 standard allergens (`celery`, `eggs`, `molluscs`, `peanuts`, `sulphites`, `tree_nuts`) + 1 custom allergen (`strawberry`).
- **Status:** **PASS**

## Dry Run 2: Text Analysis — Derived Allergen (`sodium caseinate` & `wheat flour`)
- **Feature:** Text Ingredient Analysis & Ontology Graph Reasoning
- **Trigger:** `POST /api/analyze/text` with `{"ingredients_text": "wheat flour, sodium caseinate, sugar", "product_name": "Audit Test Biscuit"}`
- **Backend Path:** `routes/analyze.py::analyze_text` → `LabelTextAdapter.convert()` → `engine/service.py::analyze_for_user` → `normalize_ingredients()` → `KnowledgeBase` traversal → `assess()` (`R1.present_ingredient`) → `template_explanation()` → `Assessment` DB insert
- **Actual Result:** `200 OK` (94 ms).
  - `other_allergens` detected `gluten` (`PRESENT`, path: `wheat flour, derived from wheat`), `milk` (`PRESENT`, path: `sodium caseinate, derived from casein, is a protein of milk`), and `wheat` (`PRESENT`, path: `wheat flour, derived from wheat`).
  - `your_allergens` (for the customer's 7 profile allergens) returned `NOT_LISTED_IN_VERIFIED_RECORDS` (`R5.not_listed_verified`).
  - `explanation_source`: `"template"`. Saved to `assessments`.
- **Status:** **PASS**

## Dry Run 3: Text Analysis — Look-Alike Exclusion & Cross-Contact (`cocoa butter` + `May contain peanuts`)
- **Feature:** Look-alike Exclusion + Precautionary Statement Handling
- **Trigger:** `POST /api/analyze/text` with `{"ingredients_text": "sugar, cocoa butter", "may_contain_text": "May contain peanuts", "product_name": "Audit Test Choc"}`
- **Actual Result:** `200 OK` (66 ms).
  - `overall_outcome`: `POSSIBLE_CROSS_CONTACT`.
  - `peanuts` (in user profile): `POSSIBLE_CROSS_CONTACT` via rule `R2.cross_contact_declared`.
  - `cocoa butter` did **not** trigger `milk` (look-alike exclusion held).
- **Status:** **PASS**

## Dry Run 4: Text Analysis — Unresolved / General Terms (`spices`, `xyzunknown123`)
- **Feature:** Uncertainty & Unresolved Ingredient Handling
- **Trigger:** `POST /api/analyze/text` with `{"ingredients_text": "sugar, spices, xyzunknown123", "product_name": "Audit Test Unknown"}`
- **Actual Result:** `200 OK` (64 ms).
  - `overall_outcome`: `UNKNOWN`. `xyzunknown123` remained unresolved and blocked `NOT_LISTED_IN_VERIFIED_RECORDS` (`R6.absence_not_supported`, `B.no_eligible_source`).
- **Status:** **PASS**

## Dry Run 5: Packaged Food — Invalid Barcode
- **Feature:** Packaged Food Barcode Validation & Graceful Fallback
- **Trigger:** `POST /api/analyze/packaged` (`multipart/form-data`, `barcode="12345"`)
- **Backend Path:** `routes/packaged.py::analyze_packaged` → `run_packaged_pipeline()` → `normalize_barcode("12345")` (fails GTIN check digit) → `assess()` with 0 sources
- **Actual Result:** `200 OK` (engine `duration_ms: 5`).
  - `overall_outcome`: `UNKNOWN` for all 7 allergens (`R6.absence_not_supported`, `B.no_eligible_source`).
  - `limitations`: `["The barcode entered is not a valid EAN/UPC number and was ignored.", "No ingredient information was available."]`.
  - Saved `assessment_id: 7` in PostgreSQL.
- **Status:** **PASS**

## Dry Run 6: Packaged Food — Live Open Food Facts Lookup (`5000159407236`)
- **Feature:** Packaged Food External Database Lookup & Product Snapshot
- **Trigger:** `POST /api/analyze/packaged` (`barcode="5000159407236"`)
- **Backend Path:** `OpenFoodFactsAdapter.lookup("5000159407236")` → live HTTP GET to `world.openfoodfacts.org` → `record_snapshot()` → `assess()`
- **Actual Result:** `200 OK`.
  - Product identified: `Mars` (`identification_method="barcode"`, `identity_confidence=0.95`, `confident=true`).
  - `overall_outcome`: `PRESENT` (peanuts/eggs/etc. matched against user profile).
  - Steps: `barcode:done, ocr:skipped, product_lookup:done, external_pages:skipped, analysis:done`.
- **Status:** **PASS**

## Dry Run 7: Restaurant Food — Registered Dish (`Spice Route Kitchen` / `Butter Chicken`)
- **Feature:** Restaurant Directory + Branch-Scoped Recipe Version Assessment
- **Trigger:** `GET /api/public/restaurants?q=Spice` → `GET /api/public/restaurants/1/branches/1/menu` → `POST /api/analyze/restaurant` (`restaurant_id=1`, `branch_id=1`, `menu_item_id=1`)
- **Backend Path:** `run_restaurant_pipeline()` → `current_version()` → `RestaurantRecordAdapter` + `CustomerReportsAdapter` → `assess()`
- **Actual Result:** `200 OK`.
  - Dish: `Butter Chicken`, `verification_status: "verified"`.
  - `overall_outcome`: `PRESENT` (tree_nuts/cashew or declared allergens matched).
  - Steps: `dish_match:done, restaurant_records:done, analysis:done`.
- **Status:** **PASS**

## Dry Run 8: Role Boundaries & Tenant Isolation
- **Feature:** RBAC & Multi-Tenant Isolation
- **Triggers:**
  - Unauthenticated `GET /api/me/allergy-profile` → `401 Unauthorized` (**PASS**)
  - Unauthenticated `GET /api/knowledge/decision-matrix` → `401 Unauthorized` (**FAIL** vs `SECURITY.md` which documents it as public)
  - Restaurant Owner (`owner@demo.allergyguard.app`) calling `GET /api/me/allergy-profile` → `403 Forbidden` (**PASS**)
  - Restaurant Owner calling `GET /api/admin/metrics` → `403 Forbidden` (**PASS**)
  - Restaurant Owner calling `GET /api/restaurants/1`, `/menu`, `/feedback`, `/review-queue`, `/audit` → all `200 OK` (**PASS**)
  - Admin (`admin@demo.allergyguard.app`) calling `GET /api/admin/metrics?hours=24`, `/assessments`, `/audit`, `/sources`, `/review-queue/summary`, `/knowledge/summary`, `/knowledge/regulatory` → all `200 OK` (**PASS**)
