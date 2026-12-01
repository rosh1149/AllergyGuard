# AllergyGuard: User Research & UX Findings

**Date:** 2026-12-02  
**Note on Evidence:** Published research findings and regulatory references are cited explicitly below. Design hypotheses and simulated walkthrough observations are labelled as hypotheses/simulations; no fabricated user interviews or survey statistics are included.

---

## 1. Research Methodology & Credible Sources

1. **Food-Label Comprehension & Shopping Behaviour**:
   - Barnett, J. et al. (2011). *Using 'may contain' labelling to manage food allergy risk*, *Clinical & Experimental Allergy* — documented that consumers frequently misinterpret precautionary allergen labelling (PAL, e.g., "may contain") as either safe or inconsistent, and struggle with small print and unfamiliar derivative names (e.g., *casein*, *whey*, *lecithin*).
   - **FSSAI Food Safety and Standards (Labelling and Display) Regulations, 2020** (India) — mandates declaration of major allergens (cereals containing gluten, crustacea, milk, egg, fish, peanuts, tree nuts, soy, sulphites >= 10 mg/kg) and highlights the gap in unpackaged/traditional Indian food terminology.
2. **Restaurant Dining & Communication**:
   - Leftwich, J. et al. (2011). *The challenges for nut-allergic consumers of eating out*, *Clinical & Experimental Allergy* — found that diners hesitate to ask staff repeatedly due to social embarrassment, fear of miscommunication, and uncertainty about cross-contact in shared kitchens.
   - Sicherer, S. H. & Sampson, H. A. (2018). *Food allergy: A review and update on epidemiology, pathogenesis, diagnosis, prevention, and management*, *JACI* — underscores that accidental exposures frequently occur in restaurants and from misread ingredient derivatives.
3. **Accessibility & Usability**:
   - **W3C WCAG 2.2 AA** (44×44 px touch targets, >= 4.5:1 contrast, non-color-only status indicators, keyboard/screen-reader landmarks).
   - **Nielsen Norman Group (NN/g) Usability Heuristics** — visibility of system status, recognition rather than recall, error recovery without losing user input, and progressive disclosure.

---

## 2. User Personas & Jobs-to-be-Done (JTBD)

| Persona | Context | Primary Job-to-be-Done | Key Pain Points |
|---|---|---|---|
| **1. Shopping Adult** (e.g., 32y, peanut & milk allergy) | Grocery aisle, one hand holding product | *"When I'm in a store aisle, I want to scan or type a barcode/label quickly so I know if my allergens or hidden derivatives are present."* | Small print, OCR typos requiring full re-entry, uncertainty whether barcode matches physical package. |
| **2. Parent / Caregiver** (managing child's multiple allergies) | School snacks, family dining | *"When checking food for my child, I want unmistakable warnings and source transparency so I never mistake missing info for safe."* | Technical jargon, hidden milk/nut derivatives, unclear "unknown" vs "not listed". |
| **3. Marathi / Hindi Speaker** (e.g., 65y older adult or non-English-first shopper) | Home & local markets | *"When using the app in Marathi or Hindi, I want clear everyday terminology and large readable controls so I don't need help."* | English-only ingredient terms (*hing*, *besan*, *casein*), small buttons, mixed-script layouts. |
| **4. Dining-Out Customer** | Busy restaurant, noisy table | *"When ordering at a restaurant, I want to know if this exact branch verified the dish, or show a polite allergy card in the staff's language."* | Social hesitation, unverified menus, repeating allergies verbally every visit. |
| **5. Restaurant Owner / Staff** | Kitchen & menu updates | *"When updating a dish recipe, I want to record ingredients and cross-contact clearly and mark verified versions."* | Unclear difference between draft/saved vs verified recipes. |

---

## 3. Customer Journey Friction Inventory (Baseline Inspection)

| Workflow | Current Friction Identified | Severity | Recommended UX Fix |
|---|---|---|---|
| **Packaged Food Check (`/check/packaged`)** | If OCR extracts text with a minor typo (`Caseln` or missed word), the user can view `ocrTextSummary` in a `<details>` box, **but has no 1-click way to edit & re-check that extracted text** without manually copying and navigating to `/check/text`. | **High** | Add **"Edit extracted text & re-check"** button directly inside the OCR result panel that pre-fills `/check/text` via router state. |
| **Ingredient List Check (`/check/text`)** | First-time or low-tech users see an empty `<textarea>` with no quick-try examples, and no direct shortcut to **Hidden Ingredient Detector** when an unfamiliar term appears. | **Medium** | Add 1-click example chips (`Biscuit label`, `Indian masala / snack`, `Chocolate bar`) and preserve input on error + link to Hidden Detector. |
| **Restaurant Check (`/check/restaurant`)** | Diners have to navigate away to `/passport` to show a multilingual allergy card to their server; location active status ("Searching within X km") isn't summarized clearly; no 1-click favourite/pinned restaurant shortcut. | **High** | Add an inline, collapsible **"Show server allergy card (EN / मराठी / हिन्दी)"** directly on `/check/restaurant` using the user's saved profile, plus clear location radius status badge and 1-click favourite restaurant pins. |
| **Home (`/`)** | Has good hero & 3 check cards, plus recent checks, but lacks a direct **1-click "Check again"** on recent checks and quick-access pills for **Indian Dictionary**, **Hidden Detector**, and **Allergy Passport**. | **Medium** | Add quick-access tool links and direct re-check links on recent checks without adding chart clutter. |
| **Assessment Results (`ResultView.tsx`)** | Shows Verdict + At-a-glance + Details + Sources, but lacks an explicit **"What to do next"** action strip tailored to `UNKNOWN` / `POSSIBLE_CROSS_CONTACT` / `PRESENT` / `NOT_LISTED_IN_VERIFIED_RECORDS`. | **Medium** | Add a concise **"Next step"** guidance block right below the verdict with contextual action links (e.g., Ask Staff Questions, Edit Extracted Text, or Check Physical Label). |

---

## 4. Prioritized Implementation Plan

1. **Priority 1 (Essential Usability)**:
   - `PackagedCheck.tsx`: 1-click **"Edit extracted text & re-check"** -> `/check/text` with pre-filled `ingredients_text` + `product_name`.
   - `TextCheck.tsx`: Accept pre-filled `location.state`, add 1-click example chips, and link to `/tools/hidden-detector`.
   - `ResultView.tsx`: Add contextual **"What to do next"** guidance & action links under the verdict.
2. **Priority 2 (Practical Everyday Usefulness)**:
   - `RestaurantCheck.tsx`: Add inline **Multilingual Server Allergy Card (`en`/`mr`/`hi`)** using the user's saved allergy profile, clear active-location status indicator, and 1-click **Favourite Restaurants** pin/unpin (stored as non-sensitive `{id, name}` IDs in `localStorage`, never storing allergy data).
   - `Home.tsx`: Add concise quick-tool shortcuts (`Indian Dictionary`, `Hidden Detector`, `Allergy Passport`) and direct re-check links.
3. **Priority 3 (Simulated Task Walkthroughs)**:
   - Execute 10 realistic task-based Playwright walkthroughs across desktop & mobile, English & Marathi, and document all results in `audit-report/14_USER_EXPERIENCE_IMPLEMENTATION.md`.
