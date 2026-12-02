# Final UX Regression Report

**Date:** 2026-12-02  
**Target:** `http://localhost:8080` (Docker Compose production-built frontend + FastAPI backend + PostgreSQL 16.15)

---

## 1. Page-by-Page & Viewport Verification

| Page / Area | Desktop (`1440×900`) | Tablet (`768×1024`) | Mobile (`390×844`) | Status |
|---|---|---|---|---|
| Home (`/`) | Warm sage sidebar, collapse/expand (`248px` ↔ `72px`), footer at bottom (`y = 2526`) | Tested via shared shell | Tested via shared shell | **PASS** |
| My Allergies (`/profile`) | Balanced 2-column `.profile-layout`, footer at `y = 1012` | `753.4px <= 768px`, no overflow, drawer button visible | `375.9px <= 390px`, zero horizontal overflow, drawer opens/closes | **PASS** |
| My Suggestions (`/feedback`) | Clean `1080px` layout, footer below `<main>` (`y = 668.6`), no mid-viewport float | Shared shell | Shared shell | **PASS** |
| Community (`/community`) | `View Insights & Report` opens fixed `.modal-backdrop` (`332.6, 20, 760×860.2`) without page scroll; inline validation & Escape close work | — | — | **PASS** |
| Allergy Passport (`/passport`) | Botanical card, `en`/`mr`/`hi` switching, save prefs (`200`), share create (`201`) & revoke (`204`), `.passport-print-root` outside `.app-shell` | `753.4px <= 768px`, zero overflow | Header fits (`375.9px`); `PageHeader` `action` `maxWidth: "100%"` fix applied & rebuilt for button wrapping | **PASS (after final edit)** |
| Past Checks (`/history/38`) | Level 1 `Plain-language explanation` open; Level 2 `Detected ingredients`, `Evidence and sources`, `Technical processing details` collapsed; expanded NER shows real names | — | — | **PASS** |

---

## 2. Accessibility, Console & Network Summary

- **Landmarks:** Removed duplicate inner `<main>` in `DashboardLayout.tsx` and `AdminPages.tsx`; single `<main id="main-content">` per page.
- **Accordions (`Disclosure`):** Semantic `<button aria-expanded aria-controls>` with `ChevronDownIcon`, hover, and `focus-visible` ring.
- **Modal (`CommunityIntelligence.tsx`):** `role="dialog"`, `aria-modal="true"`, `aria-labelledby`, Escape key close, focus moved to heading on open.
- **Console & HTTP Errors:** `0` console errors and `0` HTTP 4xx/5xx responses observed across verified customer UX flows.
