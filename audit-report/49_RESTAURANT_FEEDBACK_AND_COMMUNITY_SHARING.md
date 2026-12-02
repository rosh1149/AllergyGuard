# Restaurant Feedback & Community Knowledge Sharing Report

**Date:** 2026-12-02

---

## 1. Two Independent Customer Workflows

| Aspect | Workflow A: Restaurant Feedback & Allergy Alerts | Workflow B: Community Allergy Knowledge Sharing |
| :--- | :--- | :--- |
| **Frontend Entry** | `Send Feedback to Restaurant` (`/community/restaurant-feedback`) | `Share Finding With the AllergyGuard Community` (`/community/share`) |
| **Confirmation Page** | `/community/reports/:reportId` (never redirects to `/feedback` Suggestions) | `/community/share/:contributionId` |
| **Backend Endpoints** | `POST /api/community/reports`, `GET /api/community/reports/mine` | `POST /api/community/contributions`, `GET /api/community/contributions/match`, `POST .../react`, `POST .../withdraw` |
| **Database Tables** | `community_reports`, `restaurant_report_responses` | `community_contributions`, `community_confirmations` |
| **Trust Rule** | Customer experience report; restaurant response is a declaration, not proof of safety | `COMMUNITY_CONFIRMED` increases visibility; never becomes `ADMIN_APPROVED` without Reviewer + Admin approval |

## 2. Matching & Privacy
- `GET /api/community/contributions/match` matches on `normalized_concept` (keeping `peanut` distinct from `tree_nuts`), `brand`, `product_variant`, `restaurant_id`, and `dish_name`, flagging `exact_branch_match` and `has_conflict`.
- `CommunityMatches` renders **Community Reports and Confirmations** on `RestaurantCheck.tsx` without exposing private user allergy profiles or personal notes.
