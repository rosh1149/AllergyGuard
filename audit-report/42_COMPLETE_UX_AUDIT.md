# Complete Application-Wide UX Audit

**Audit Date:** 2026-12-02  
**Scope:** Full AllergyGuard React + TypeScript frontend (`frontend/src/`), CSS design system (`styles.css`, `tokens.css`), and backend Passport/Assessment payloads.

---

## 1. Layout, Navigation & Footer Issues

| # | Page / Component | Observed Behaviour | Why Confusing / Visually Weak | Severity | Recommended Solution | Scope |
|---|---|---|---|---|---|---|
| 1 | `App.tsx` / `styles.css` (`.app-sidebar`) | Sidebar uses `#ffffff` (`var(--ag-surface)`), identical to card surfaces and close to `#faf8f4`. | Sidebar visually blends into main content; lacks botanical identity separation. | **High** | Give `.app-sidebar` a subtle warm sage/botanical surface (`#eef3ee` / `#edf3ee`), subtle right border & shadow, clearer active pill, and distinct hover/focus states. | App-wide |
| 2 | `App.tsx` / `styles.css` (`.app-sidebar`, `.app-shell`, `.app-body`, `.site-footer`) | `.app-sidebar` has `height: calc(100vh - 62px); position: sticky; top: 62px;`, forcing `.app-body` to `100vh - 62px` or causing footer placement anomalies on short pages and scroll coupling. | On short pages, footer can sit awkwardly or sidebar/footer feel disconnected; collapse control can scroll out of view if sidebar overflows. | **High** | Use clean flex shell (`min-height: 100vh`), keep `.app-sidebar` sticky with `max-height: calc(100vh - 62px)`, independent `.sidebar-links` scroll (`overflow-y: auto`), anchored `.sidebar-footer`, and `.app-main` flex column so `.site-footer` naturally sits at the bottom of `.app-main` without overlapping the sidebar. | App-wide |
| 3 | `DashboardLayout.tsx` & `AdminPages.tsx` | Inner `<main>` rendered inside outer `<main id="main-content">`. | Invalid nested `<main>` landmarks for screen readers. | **Medium** | Replace inner `<main>` with `<div className="dash-content">`. | Restaurant & Admin |

---

## 2. Content Width & Spacing Issues

| # | Page / Component | Observed Behaviour | Why Confusing / Visually Weak | Severity | Recommended Solution | Scope |
|---|---|---|---|---|---|---|
| 4 | `Profile.tsx` (My Allergies & My Suggestions), `History.tsx`, `FoodLabelGuide.tsx`, `PackagedCheck.tsx`, `RestaurantCheck.tsx`, `TextCheck.tsx` | All use `.page.narrow` (`max-width: 760px` vs `--ag-max-page: 1140px`). | Leaves ~200px+ empty gutters on both sides on desktop screens, making forms look cramped in the middle of an empty canvas. | **High** | Standardize `.page` / `.page.narrow` around a consistent `1140px` (`1100–1200px`) container with responsive 2-column / structured grids where appropriate and readable line lengths (`max-width: 68ch` on prose). | Repeated (6 customer pages) |

---

## 3. Interactive Flow & Viewport Issues

| # | Page / Component | Observed Behaviour | Why Confusing / Visually Weak | Severity | Recommended Solution | Scope |
|---|---|---|---|---|---|---|
| 5 | `CommunityIntelligence.tsx` (`View Insights & Report`) | Clicking `View Insights & Report` sets `selected` state and renders the Insights & Report panel below the entire 15-dish list. | Opens content below the viewport; user thinks the button did nothing until they scroll down manually. | **High** | Render dish Insights & Report in a centered/slide-over accessible modal dialog with Escape/backdrop close, focus management, clear close button, preserved form state, inline validation, and duplicate-submit guard. | Isolated (`CommunityIntelligence.tsx`) |

---

## 4. Allergy Passport & PDF Generation Issues

| # | Page / Component | Observed Behaviour | Why Confusing / Visually Weak | Severity | Recommended Solution | Scope |
|---|---|---|---|---|---|---|
| 6 | `AllergyPassportPage.tsx` (Passport Card UI) | Renders as a plain `.card` with a left border, rectangular red allergen boxes, and repeated English/Marathi/Hindi lines + truncated aliases. | Feels like a raw web form rather than a trustworthy personal food-allergy identification document; high reading burden. | **High** | Redesign into a refined botanical-green & warm-ivory personal Food Allergy Passport with clear A–G hierarchy (Identity header, Visual allergy summary, Prominent Restaurant Instructions, Cross-contact note, Expandable/compact aliases, Optional Emergency Contact, Safety disclaimer) and clean 2-column Preferences & Privacy panel. | `AllergyPassportPage.tsx` & `SharedPassportViewPage` |
| 7 | `AllergyPassportPage.tsx` (`window.print()`) & `styles.css` (`@media print`) | `window.print()` prints the full webpage including `.app-sidebar` (missing from `@media print`), page header, and `Active & Past Share Links` card. | Produces a broken multi-page webpage printout with tiny headers, share-link management, and wasted whitespace. | **Critical** | Build a dedicated print/PDF layout (`PassportPrintDocument`) hidden on screen and exclusively rendered in `@media print` (hiding `.app-shell`), supporting two formats: **Quick Allergy Card** (compact 1-page) and **Detailed Allergy Passport** (full multilingual + aliases + cross-contact + emergency contact), with proper `Noto Sans Devanagari` rendering for Marathi/Hindi and clean output document titles. | `AllergyPassportPage.tsx` & `styles.css` |

---

## 5. Expandable Sections & Past Checks Issues

| # | Page / Component | Observed Behaviour | Why Confusing / Visually Weak | Severity | Recommended Solution | Scope |
|---|---|---|---|---|---|---|
| 8 | `ResultView.tsx` & `styles.css` (`<details>` / `<summary>`) | Uses unstyled browser `<details>` boxes that look like static cards with small default triangles and no explanatory subtitle. | Users cannot easily tell sections are expandable or what is inside before clicking. | **Medium** | Create a reusable `Accordion` / `Disclosure` component (`ui.tsx`) with clear heading, subtitle, dynamic count/timing badge, animated chevron, `aria-expanded`, hover/focus states, and consistent styling. | Repeated (`ResultView.tsx`, `PackagedCheck.tsx`, `RestaurantCheck.tsx`, `AdminPages.tsx`, `Menu.tsx`) |
| 9 | `ResultView.tsx` (`HistoryDetailPage`) | Mixes everyday user info (outcome, explanation) with technical NER, FoodOn IDs, rule codes, and trace timings; NER entity list lacks fallback if `ent.text` is empty/missing. | Ordinary users are overwhelmed by NER/FoodOn/rule jargon; empty `ent.text` yields blank bullet rows. | **High** | Separate Level 1 (Everyday User Summary + Plain-Language Explanation + Limitations) from Level 2 (Advanced Technical Details collapsed by default), add safe fallback + filtering for NER entities (`ent.text || ent.normalized || ent.concept_slug`), and reduce repetitive per-allergen boilerplate while preserving exact safety distinctions. | `ResultView.tsx` & `History.tsx` |
