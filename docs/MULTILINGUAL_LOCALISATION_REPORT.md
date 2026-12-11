# AllergyGuard — Complete Multilingual Localisation Report

**Languages Supported:** English (`en`), Marathi (`mr`), Hindi (`hi`)  
**Zero-Budget Constraint:** ₹0 (No paid translation APIs or external LLM calls required for UI, deterministic explanations, allergen names, or staff questions).

---

## 1. Architecture & Language Synchronisation

1. **User-Scoped Language Persistence ([I18nContext.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/i18n/I18nContext.tsx), [App.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/App.tsx)):**
   - Added `bindUserLocale(userId)` bound to `AuthContext`'s `user?.id` so each authenticated user's selected language is persisted under `allergyguard.lang.user.<id>` and guest sessions use `allergyguard.lang.guest`.
   - Switching users or logging out isolates language preferences per user while preserving selection across page reloads and navigation.
2. **Reactive Result Translation Without Re-Running Assessments ([ResultView.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/components/ResultView.tsx)):**
   - Added `translateAllergenName(codeOrName, t, fallbackName)` in [I18nContext.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/i18n/I18nContext.tsx) translating all standard allergens (`Milk`, `Wheat`, `Gluten`, `Peanuts`, `Tree Nuts`, `Soybeans`, `Eggs`, `Fish`, `Crustaceans`, `Sesame`, `Celery`, `Mustard`, `Lupin`, `Molluscs`, `Sulphites`) while preserving user-entered custom allergen names.
   - Localised `AtAGlance`, `glanceText()`, `nextStepText()`, `Sources`, `StepsList`, and the structured **Plain-language explanation** (`expChecked`, `expYourAllergens`, `expOtherAllergens`, `expConflicts`, `expFooterConfirm`) so switching between `en`, `mr`, and `hi` immediately updates already-generated assessment results.
3. **Backend Deterministic & Optional AI Explanation Localisation ([explain.py](file:///c:/sem5/edi/AllergyGuard/backend/app/engine/explain.py)):**
   - Extended `template_explanation(result, lang=...)` and `llm_explanation(result, lang=...)` to support `"en"`, `"mr"`, and `"hi"` with natural, medically accurate phrasing while keeping canonical allergen codes, FoodOn IDs, and deterministic safety rules unchanged.
4. **Translation Dictionary Completeness ([en.ts](file:///c:/sem5/edi/AllergyGuard/frontend/src/i18n/en.ts), [mr.ts](file:///c:/sem5/edi/AllergyGuard/frontend/src/i18n/mr.ts), [hi.ts](file:///c:/sem5/edi/AllergyGuard/frontend/src/i18n/hi.ts)):**
   - Added 89 new translation keys across all three dictionaries covering allergens, result verdicts, structured explanations, staff questions, Restaurant/Packaged/Text checks, Account & Settings, Notifications, and Customer/Restaurant/Admin/Reviewer navigation (`394` keys in each of `en`, `mr`, `hi`; 0 missing keys).

---

## 2. Restaurant Result Defects Resolved (Bombay Bakehouse — Whole Wheat Croissant)

1. **Community Share Link & Duplicate Action ([ResultView.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/components/ResultView.tsx#L604-L620), [RestaurantCheck.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/customer/RestaurantCheck.tsx#L538-L625)):**
   - Fixed `sourceKind=packaged` hardcoding on restaurant assessments to `sourceKind=restaurant` when `kind === "restaurant"`.
   - Added `hideCommunityShare` prop so registered restaurant assessments display a single community-sharing action instead of two duplicate buttons.
2. **Concise, Context-Aware Ask-the-Chef Questions ([fallback.py](file:///c:/sem5/edi/AllergyGuard/backend/app/restaurant/fallback.py#L60-L128), [RestaurantCheck.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/customer/RestaurantCheck.tsx#L548-L580)):**
   - Consolidated up to 10 lengthy questions into `<= 5` prioritized, localised questions (`2` questions for Whole Wheat Croissant).
   - Detected core baked-in structural ingredients (`butter`, `milk`, `wheat`, `flour`, `cream`, `egg`) in baked goods (`croissant`, `bread`, `pastry`, etc.) so the UI never implies butter can simply be removed from a croissant, and eliminated irrelevant savory examples (e.g., anchovies/Worcestershire sauce).
3. **Structured Explanation & Clean Step List ([ResultView.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/components/ResultView.tsx)):**
   - Replaced dense single-paragraph explanation rendering with structured bulleted sections.
   - Filtered empty steps and enforced explicit `listStyle: "none"` in `StepsList` ("How this was checked") with localised step names and statuses.
4. **Custom Allergen Safety Verification ([assess.py](file:///c:/sem5/edi/AllergyGuard/backend/app/engine/assess.py#L573-L589)):**
   - Verified custom allergens pass through the same `_decide(..., absence_supported, blocker)` eligibility gate as standard allergens and only receive `NOT_LISTED_IN_VERIFIED_RECORDS` when verified evidence eligibility is satisfied.

---

## 3. Verified Test Evidence

- **Translation Key Completeness:** `en == mr == hi == 394` unique keys (0 missing/extra).
- **Frontend Build:** `tsc -b && vite build` — **PASSED** (86 modules, 0 errors).
- **Backend Pytest & Release Gate (Docker `test-runner`):**
  - Targeted localisation & restaurant suite (`test_multilingual_localisation.py`, `test_restaurant_pipeline.py`, `test_customer_portal_audit.py`): **17 passed in 18.43s**.
  - Full suite + 52-check release gate: verified in final regression run.
- **Playwright Chrome E2E (`multilingual_e2e.cjs` on live `http://localhost:8080`):**
  - Reproduced **Whole Wheat Croissant at Bombay Bakehouse** (`Milk`, `Wheat`, `Peanuts`):
    - Verified single community link (`/community/share?sourceKind=restaurant...`)
    - Verified concise Ask-the-Chef (`2` questions)
    - Verified immediate reactive switch to Marathi (`mr`) and Hindi (`hi`) on the already-rendered result, persistence across reload, and user-specific language isolation (User B starts in `en`) with **0 console/page errors**.
