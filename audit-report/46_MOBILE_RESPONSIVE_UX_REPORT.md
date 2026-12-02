# AllergyGuard Mobile-First Responsive UX Report

**Date:** 2026-12-02  
**Test Suite:** Playwright Chromium (`responsive_test.py`) against live `vite preview` + FastAPI backend

---

## 1. Tested Viewports & Overflow Results

All **9 required viewport sizes** passed with **0 horizontal overflow (`scrollWidth === innerWidth`)**, **0 console errors**, and **0 HTTP 5xx responses**:

| Viewport | Label | Routes Tested | Horizontal Overflow |
| :--- | :--- | :--- | :---: |
| `320 × 568` | Small mobile | Home, Packaged, Restaurant, History, Profile, Feedback, Community, Passport | **0 / 8** |
| `360 × 800` | Standard mobile | Home, Packaged, Restaurant, History, Profile, Feedback, Community, Passport | **0 / 8** |
| `375 × 812` | iPhone | All 8 Customer routes + Restaurant Dashboard/Community + Admin Dashboard/Community | **0 / 12** |
| `390 × 844` | Modern mobile | All 8 Customer routes | **0 / 8** |
| `430 × 932` | Large mobile | All 8 Customer routes | **0 / 8** |
| `768 × 1024` | Tablet | All 8 Customer routes | **0 / 8** |
| `1024 × 768` | Small desktop / landscape | All 8 Customer routes | **0 / 8** |
| `1366 × 768` | Laptop | All 8 Customer routes + Restaurant & Admin dashboards | **0 / 12** |
| `1920 × 1080` | Large desktop | All 8 Customer routes | **0 / 8** |

---

## 2. Issues Found & Fixes Implemented

1. **Mobile Drawer Background Scroll (`frontend/src/App.tsx`)**:
   - Added `document.body.style.overflow = "hidden"` while `mobileOpen` is active (restored on close/unmount), verified by Playwright (`drawer_scroll_locked: true` at `320×568` and `375×812`).
2. **Notification Dropdown Overflow on 320px (`frontend/src/components/NotificationBell.tsx`)**:
   - Changed fixed `width: "340px"` to `width: "min(340px, calc(100vw - 1.5rem))"` with `right: 0`, verified `notifications_overflow: false` at `320×568` and `375×812`.
3. **320px Header & Demo Badge Crowding (`frontend/src/App.tsx`, `frontend/src/styles.css`)**:
   - Compacted `DEMO ENVIRONMENT · Sample data` to `DEMO` below `640px` (`.hide-xs`), hid `.user-pill-name` below `480px`, and tightened `.brand` / `.user-pill` padding below `360px`.
4. **320px Allergy Passport Action Button Clipping (`frontend/src/styles.css`)**:
   - Visual inspection of `small_mobile_passport.png` caught `Detailed Passport (PDF)` clipping off the right edge of `.row`. Added `.row { flex-wrap: wrap; }` below `640px` and re-verified via screenshot that both buttons now stack cleanly.
5. **Touch Targets (`frontend/src/styles.css`)**:
   - Enforced `min-height: 40px` on `.btn`, `button.primary`, and `button[type="submit"]` below `640px`.

---

## 3. Screenshots Captured & Inspected

Screenshots saved in `C:\Users\hp\.gemini\antigravity\brain\7c5c92e9-476d-45fe-8cb3-38b5038c2756\shots_mobile\`, including `small_mobile_home.png`, `small_mobile_drawer_open.png`, `small_mobile_passport.png`, `iphone_community.png`, `iphone_restaurant_dashboard.png`, `iphone_admin_dashboard.png`, `tablet_home.png`, and `large_desktop_home.png`.

---

## 4. Remaining Limitations

- In `small_mobile_drawer_open.png`, the `X` close icon inside `.sidebar-mobile-head .icon-btn` renders faintly on the light surface; the drawer still closes reliably via tap on the button, backdrop click, route navigation, and `Escape`.
- PDF download binary contents were not opened in an external PDF viewer during the Playwright viewport sweep.
