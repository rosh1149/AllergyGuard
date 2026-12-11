# AllergyGuard — Customer Portal UI Verification

- **Design Preservation:** Retained green/cream palette, typography, sidebar layout, and `en` / `hi` / `mr` internationalization.
- **Playwright Desktop (`1280x800`) & Mobile (`390x844`):** Verified zero console errors, zero uncaught page errors, and zero 404 network failures after fixing 6 `/api/api/community/` path bugs in [CommunityWorkflows.tsx](file:///c:/sem5/edi/AllergyGuard/frontend/src/pages/community/CommunityWorkflows.tsx).
- **Key Verified UI Changes:**
  - Active customer allergens bar with `Edit profile` shortcut on both `/check/restaurant` and `/check/packaged`.
  - `Show allergy card` moved to `/check/restaurant` header; `Check any dish` and `View menu` labels updated; expandable `<details>` for optional restaurant/location/menu notes.
  - `/account` (`AccountSettingsPage`) added to user menu and customer router.
