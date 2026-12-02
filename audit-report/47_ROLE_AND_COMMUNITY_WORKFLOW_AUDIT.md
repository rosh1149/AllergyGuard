# Role Separation, Dashboard UX, Passport PDF, and Community Workflows Audit

**Date:** 2026-12-02  
**Project:** `C:\sem5\edi\AllergyGuard`

---

## 1. Current Implementation & Root Causes Found

### A. Knowledge Reviewer vs Knowledge Admin Role Confusion
- **Root Cause:** `UserRole` (`backend/app/models/user.py`) only defines `customer`, `restaurant`, and `admin`. In `backend/app/seed/seed.py`, `reviewer@demo.allergyguard.app` is created with `role = UserRole.admin` — identical to `admin@demo.allergyguard.app`.
- **Impact:**
  - `require_admin` (`backend/app/api/deps.py`) grants Reviewer full Admin permissions (including final knowledge publication, moderation, and user/system management).
  - Both accounts route to `/admin` (`AdminLayout` in `AdminPages.tsx`) and see the exact same 10-link technical sidebar (`Monitoring`, `Review queue`, `Knowledge base`, `Indian KB`, `Unidentified ingredients`, `Data sources`, `Manufacturer sites`, `Check traces`, `Audit log`, `Moderation`).

### B. Customer Feedback & Community Knowledge Sharing Combined / Redirected
- **Root Cause:**
  - `RestaurantCheck.tsx` only offers `"Suggest a correction"` (`FeedbackForm` -> `POST /api/feedback`), which is tracked under `/feedback` (**My suggestions**).
  - `CommunityIntelligence.tsx` mixes restaurant experience reporting (`POST /api/community/reports`) without a separate **Community Allergy Knowledge Sharing** workflow (`Share This Finding With the AllergyGuard Community`) for packaged products, ingredients, and dishes, and lacks dedicated confirmation/detail pages for each workflow.

### C. Allergy Passport Blank PDF Issue
- **Root Cause:**
  - `AllergyPassportPage.tsx` does **not** generate a downloadable PDF file; `triggerPrint()` calls `window.print()` on a hidden `createPortal(..., document.body)` node (`.passport-print-root`).
  - `@media print` in `styles.css:1703` sets `.app-shell, .no-print, ... { display: none !important; }`, and browsers/print-to-PDF drivers frequently produce blank or clipped pages when `overflow-x: clip` or portal timing interacts with `window.print()`, with no Unicode Devanagari PDF font embedding guaranteed.
- **Required Fix:** Generate a real, downloadable Unicode PDF (`application/pdf`) on the backend (`GET /api/indian/passport/pdf`) with embedded Latin + Devanagari fonts (supporting English, Marathi, and Hindi), plus clean print CSS.

---

## 2. Existing Functionality to Preserve
- Deterministic allergen engine (`assess.py`), 52-check evaluation gate, `FeedbackSuggestion` (`/api/feedback`, `/feedback`), `KnowledgeProposal` four-eyes logic, `CommunityReport` + `ws_manager`, `IngredientImage` discovery, and botanical AllergyGuard visual identity.

---

## 3. Planned Backend, Database & Frontend Changes
1. **Database Migration (`0007_role_separation_and_community_sharing.py`)**:
   - Add `reviewer` to `user_role` enum and update `reviewer@demo.allergyguard.app` to `UserRole.reviewer`.
   - Add `reviewer_recommendation`, `reviewer_notes`, `reviewed_by_id`, `reviewed_at` to `knowledge_proposals` and `community_reports` so items follow `Submitted -> Under Review -> Expert Reviewed -> Admin Approved/Rejected`.
   - Add `community_contributions` and `community_confirmations` tables for **Workflow B (Community Allergy Knowledge Sharing)**, keeping them separate from `community_reports` (**Workflow A: Restaurant Feedback & Allergy Alerts**) and `feedback_suggestions`.
2. **Backend Authorization & Endpoints**:
   - Add `require_reviewer` (`CurrentReviewer`) vs strict `require_admin` (`CurrentAdmin`) in `deps.py`, returning `403` when Reviewer calls Admin-only endpoints, and preventing self-approval.
   - Add `/api/reviewer/*` endpoints (view tasks, inspect evidence, add technical notes, recommend approve/reject/return).
   - Add `/api/community/contributions/*` endpoints (submit finding, list own, discover matching findings by normalized concept/brand/dish/branch, confirm, flag inaccurate/outdated, withdraw).
   - Add `GET /api/indian/passport/pdf` returning a real Unicode PDF.
3. **Frontend Redesign & Separation**:
   - Separate `/reviewer` (`ReviewerDashboard`) and `/admin` (`AdminDashboard`) layouts and routes.
   - Separate **Workflow A** (`/restaurants/feedback` + dedicated report confirmation/detail view) and **Workflow B** (`/community/share` + dedicated contribution confirmation/detail view + **Community Reports and Confirmations** matching section on Check/Dish/Ingredient pages).
   - Update `AllergyPassportPage.tsx` PDF buttons to download the real backend PDF (`/api/indian/passport/pdf`).
