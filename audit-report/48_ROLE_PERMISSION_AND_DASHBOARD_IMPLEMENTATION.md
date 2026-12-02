# Role Permission & Dashboard Implementation Report

**Date:** 2026-12-02  
**Migration:** `backend/migrations/versions/0007_role_separation_and_community_sharing.py`

---

## 1. Role Separation (`UserRole.reviewer` vs `UserRole.admin`)

- **Database & Models:** Added `reviewer = "reviewer"` to `UserRole` (`backend/app/models/user.py`) and updated `reviewer@demo.allergyguard.app` in `seed.py` / `demo_extended.py`. Added `reviewer_recommendation`, `reviewer_notes`, `reviewed_by_id`, and `reviewed_at` to `KnowledgeProposal` and `CommunityReport`.
- **FastAPI Dependencies (`backend/app/api/deps.py`):**
  - `CurrentReviewer`: allows `UserRole.reviewer` or `UserRole.admin` for technical inspection and recommendations.
  - `CurrentAdmin`: strictly requires `UserRole.admin` for final approvals, publication, moderation, and user role management.
- **Reviewer Endpoints (`backend/app/api/routes/reviewer.py`):**
  - `GET /api/reviewer/tasks`, `POST /api/reviewer/proposals/{id}/recommend`, `POST /api/reviewer/reports/{id}/recommend`, `POST /api/reviewer/contributions/{id}/recommend`.
  - Reviewer attempts to call admin-only endpoints (`/api/knowledge/proposals/{id}/decision`, `/api/admin/users`, `/api/community/admin/*`) return **HTTP 403**.
  - Self-approval is blocked on both `CommunityReport` and `CommunityContribution` (`reviewed_by_id == admin.id` → **HTTP 403**).

## 2. Dedicated Role Dashboards
- **Knowledge Reviewer (`/reviewer`, `ReviewerDashboardPage`):** Dedicated sidebar (`Review Tasks`), clear purpose banner, Pending/Completed/All filters, and action flow (`Recommend Approve`, `Needs Evidence`, `Return for Correction`, `Recommend Reject`). No admin-only buttons.
- **Knowledge Admin (`/admin`, `/admin/community`):** Final approvals, moderation, audit trail, and Admin-only user role management (`GET /api/admin/users`, `PATCH /api/admin/users/{id}/role`).
