# AllergyGuard — Customer Portal Implementation Report

**Audit Source:** [customer_shraddha_audit](file:///c:/sem5/edi/AllergyGuard/project-knowledge-base/customer_shraddha_audit) (515 numbered requirements across `AUD-01` through `AUD-15`)  
**Acceptance Matrix:** [CUSTOMER_PORTAL_ACCEPTANCE_MATRIX.csv](file:///c:/sem5/edi/AllergyGuard/docs/CUSTOMER_PORTAL_ACCEPTANCE_MATRIX.csv)  
**Budget Policy:** ₹0 (PostgreSQL 16, Tesseract OCR, ZXing, Open Food Facts, self-hosted SearXNG, optional Redis 7, optional free-only OpenRouter, deterministic-first decision engine).

---

## 1. Shared Safety & Cross-Module Fixes (Work Packages A–B)

1. **Deterministic Default Explanations Across All Pipelines** ([service.py](file:///c:/sem5/edi/AllergyGuard/backend/app/engine/service.py#L194-L212)):
   - Changed `analyze_for_user(..., use_llm: bool | None = None, ...)` to honor `get_settings().use_llm_explanations_by_default` (`False` by default) instead of defaulting `use_llm=True`.
   - Eliminated multi-second LLM waiting on `/api/analyze/text` and `/api/analyze/restaurant` while preserving explicit opt-in and strict deterministic safety outcomes.
2. **Allergy Profile Freshness Invalidation** ([history.py](file:///c:/sem5/edi/AllergyGuard/backend/app/api/routes/history.py#L40-L72)):
   - Added `_current_profile_codes(user)` comparison inside `_outdated()` against each stored assessment's `result.your_allergens` codes.
   - Any addition/removal of standard or custom allergens now marks prior assessments `outdated = True` with `"Your saved allergy profile has changed since this check."`
3. **Readable Allergen Labels** ([useAllergens.ts](file:///c:/sem5/edi/AllergyGuard/frontend/src/components/useAllergens.ts#L25-L56)):
   - Added shared `formatAllergenName(codeOrName, byCode)` helper to format internal codes (`tree_nuts`, `sesame_seeds`, `custom:...`) into human-readable names across History insights and customer UI.

## 2. Restaurant Food & Packaged Food Improvements (Work Packages C–D)

1. **Unregistered "Check any dish" Workflow (`RF-20`, `RF-21`, `RF-22`)**:
   - [restaurant_analysis.py](file:///c:/sem5/edi/AllergyGuard/backend/app/api/routes/restaurant_analysis.py#L14-L53) & [pipeline.py](file:///c:/sem5/edi/AllergyGuard/backend/app/restaurant/pipeline.py#L115-L345): Removed mandatory `restaurant_name` requirement when `restaurant_id is None` (defaults to `"Unregistered restaurant"`), and added optional `known_ingredients` + `staff_notes` form fields evaluated via `LabelTextAdapter` with `used_for_absence=False` (`verification="customer_provided_unverified"`).
   - [RestaurantCheck.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/customer/RestaurantCheck.tsx): Added active customer allergens strip with `Edit profile` shortcut (`RF-05`), moved `Show allergy card` into header (`RF-03`), renamed tab to `Check any dish` (`RF-06`) and `Select` to `View menu` (`RF-15`), made `Dish name` primary required input (`RF-20`), placed optional restaurant/location/menu description/staff notes in expandable `<details>` (`RF-21`, `RF-22`), and added `?dish=` query pre-fill.
2. **Packaged Food Recovery & Context (`PF-01`–`PF-07`)**:
   - [PackagedCheck.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/customer/PackagedCheck.tsx) & [TextCheck.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/customer/TextCheck.tsx): Added active customer allergens strip, `?barcode=` / `?product=` query pre-fill for History re-checks, and direct `"Or enter ingredients manually"` recovery links both below the form and inside `targeted_requests`.

## 3. History, Community, Account & Navigation Fixes (Work Packages E–L)

1. **History Re-check & Readable Detections** ([History.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/customer/History.tsx)):
   - Updated frequent allergen labels to use `formatAllergenName()`, and added `recheckUrl()` so `"Check again"` pre-fills product/barcode/dish parameters.
2. **Dedicated Account & Settings Page (`AC-01`–`AC-28`)** ([AccountSettings.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/customer/AccountSettings.tsx), [App.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/App.tsx)):
   - Added `/account` route and top-bar dropdown entry with Account Summary, **Change Password** (`POST /api/auth/change-password` updating JWT and revoking prior sessions), **Notification Preferences** (`GET/PUT /api/community/notifications/preferences`), **Privacy & External Processing Notices**, **Data Export** (`GET /api/me/export`), and **Account Deletion** (`DELETE /api/me`).
3. **Community Endpoint Bug Fix (`CM-*`, `SG-*`)** ([CommunityWorkflows.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/community/CommunityWorkflows.tsx)):
   - Fixed 6 double-prefixed `/api/community/...` calls (which resolved to `/api/api/community/...` and returned HTTP 404) to `/community/...`.
