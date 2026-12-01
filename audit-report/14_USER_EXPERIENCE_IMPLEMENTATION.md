# AllergyGuard: User-Centred UX Implementation Report

**Date:** 2026-12-02  
**Note:** All task walkthroughs below are **simulated automated Playwright walkthroughs** against `http://localhost:8080`, not real human participant trials.

---

## 1. Implemented UX Improvements & Reduced Workflow Steps

| Screen / Component | UX Improvement Implemented | Friction Reduced | Status |
|---|---|---|---|
| **Packaged Food Check** ([PackagedCheck.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/customer/PackagedCheck.tsx)) | Added 1-click **"Edit extracted text & re-check"** inside OCR panel (navigates to `/check/text` with pre-filled `ingredients_text` and `product_name`), plus **"Clear & check another product"** reset button. | Eliminates manual copy-paste and re-typing when OCR misreads a word in a store aisle. | **Implemented & verified** |
| **Ingredient List Check** ([TextCheck.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/customer/TextCheck.tsx)) | Added 3 1-click quick-example chips (`Biscuit label`, `Indian snack / masala`, `Chocolate bar`), `location.state` pre-fill support, and contextual links to `Hidden Ingredient Detector` and `Indian Ingredient Dictionary`. | Removes blank-form hesitation and connects unfamiliar terms directly to ingredient tracing. | **Implemented & verified** |
| **Restaurant Check** ([RestaurantCheck.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/customer/RestaurantCheck.tsx)) | Added inline collapsible **Server Allergy Card (`EN / मराठी / हिन्दी`)** built from the user's saved profile (with explicit non-guarantee disclaimer), active-location status badge (`Location active (X km)`), and 1-click **Pin / Favourite restaurant** (`☆`/`★`) storing only `{id, name}` IDs. | Eliminates navigating away to `/passport` while ordering and speeds up repeat restaurant checks. | **Implemented & verified** |
| **Assessment Results** ([ResultView.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/components/ResultView.tsx)) | Added a concise **"Next step"** guidance strip inside the Verdict header tailored to each of the 4 outcomes (`PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, `NOT_LISTED_IN_VERIFIED_RECORDS`) with a direct link to `/guide`. | Answers *"What should I do next?"* immediately at glance level without hiding warnings. | **Implemented & verified** |
| **Homepage** ([Home.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/customer/Home.tsx)) | Added 1-click quick-tool chips (`Indian Ingredient Dictionary`, `Hidden Ingredient Detector`, `Allergy Passport`) directly in the hero. | Improves discoverability of everyday Indian & passport tools from the landing screen. | **Implemented & verified** |

---

## 2. Simulated Task-Based Walkthrough Results (`http://localhost:8080`)

| # | Simulated User Task | Elapsed | Console / 5xx Errors | Result |
|---|---|---|---|---|
| 1 | Packaged biscuit OCR → 1-click edit & re-check | `2.19s` | `0` | **PASS** |
| 2 | Restaurant dish check + inline server allergy card | `1.95s` | `0` | **PASS** |
| 3 | Text quick-example → Hidden Ingredient Detector | `0.41s` | `0` | **PASS** |
| 4 | View Personal Allergy Passport | `0.18s` | `0` | **PASS** |
| 5 | Find earlier assessment in Past Checks | `0.31s` | `0` | **PASS** |
| 6 | View & verify Allergy Profile | `0.15s` | `0` | **PASS** |
| 7 | Switch language to Marathi & back | `0.25s` | `0` | **PASS** |
| 8 | Unregistered restaurant fallback check | `0.30s` | `0` | **PASS** |

---

## 3. Build & Regression Status
- `cd frontend; npm run build` (`tsc -b && vite build`): **PASSED** (80 modules, 0 TypeScript errors).
- `docker compose up -d --build frontend`: **PASSED** (serving live on `http://localhost:8080`).

## 4. Remaining Gaps & External Dependencies
- Simulated walkthroughs do not substitute for moderated usability testing with real food-allergy participants.
- Real-world 50-photo OCR evaluation (`docs/OCR_REAL_WORLD_EVALUATION.md`) and independent expert review (`docs/EXPERT_REVIEW_WORKFLOW.md`) remain external validation tasks.
