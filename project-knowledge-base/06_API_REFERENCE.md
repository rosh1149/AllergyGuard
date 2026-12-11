# 06 — API Reference (Verified Route Inventory)

All **142 registered endpoints** (141 HTTP + 1 WebSocket) from `backend/app/main.py` and `backend/app/api/routes/*.py`, mounted under `/api`.

## 1. Health, Auth & Customer Account
| Method | Full Route | Auth / Role | Purpose | Source |
|---|---|---|---|---|
| `GET` | `/api/health` | Public | DB `SELECT 1` health + `demo_mode` flag | `main.py:80` |
| `POST` | `/api/auth/register/customer` | Public | Register customer + required allergy profile | `auth.py:24` |
| `POST` | `/api/auth/register/restaurant` | Public | Register restaurant owner + restaurant + branch | `auth.py:43` |
| `POST` | `/api/auth/login` | Public | JWT login (5-failure lockout, HTTP 429) | `auth.py:54` |
| `GET` | `/api/auth/me` | `CurrentUser` | Current user info | `auth.py:72` |
| `GET` | `/api/me/allergy-profile` | `CurrentCustomer` | Get saved allergens & custom terms | `profile.py:11` |
| `PUT` | `/api/me/allergy-profile` | `CurrentCustomer` | Update allergies + enqueue image discovery | `profile.py:16` |
| `GET` | `/api/allergens` | Public | List 15 allergens (`?jurisdiction=EU\|US\|IN`) | `allergens.py:12` |
| `GET` | `/api/me/export` | `CurrentCustomer` | Export account, profile, assessments, feedback | `account.py:17` |
| `DELETE` | `/api/me` | `CurrentCustomer` | Delete account (requires password) | `account.py:37` |

## 2. Core Analysis & History
| Method | Full Route | Auth / Role | Purpose | Source |
|---|---|---|---|---|
| `POST` | `/api/analyze/text` | `CurrentCustomer` | Analyze typed ingredient & may-contain text | `analyze.py:21` |
| `POST` | `/api/analyze/packaged` | `CurrentCustomer` | Parallel packaged-food analysis (<=3 photos, barcode, name, `Idempotency-Key`) | `packaged.py:51` |
| `POST` | `/api/analyze/restaurant` | `CurrentCustomer` | Registered or unregistered restaurant dish check | `restaurant_analysis.py:12` |
| `GET` | `/api/me/assessments` | `CurrentCustomer` | List saved assessments with `outdated` check | `history.py:70` |
| `GET` | `/api/me/assessments/count` | `CurrentCustomer` | Count customer's assessments | `history.py:80` |
| `GET` | `/api/me/assessments/{assessment_id}` | `CurrentCustomer` | Full assessment detail & sources | `history.py:85` |
| `DELETE` | `/api/me/assessments/{assessment_id}` | `CurrentCustomer` | Delete saved assessment | `history.py:93` |

## 3. Public Restaurant Directory & Legacy Feedback
| Method | Full Route | Auth / Role | Purpose | Source |
|---|---|---|---|---|
| `GET` | `/api/public/restaurants` | `CurrentUser` | Search active restaurants & branches (no recipes) | `public.py:41` |
| `POST` | `/api/public/restaurants/search` | `CurrentUser` | Nearby Haversine search (coords in body, not logged) | `public.py:68` |
| `GET` | `/api/public/restaurants/{restaurant_id}/branches/{branch_id}/menu` | `CurrentUser` | Public branch menu item names/categories | `public.py:102` |
| `POST` | `/api/feedback` | `CurrentCustomer` | Submit dish correction suggestion | `feedback.py:12` |
| `GET` | `/api/me/feedback` | `CurrentCustomer` | List customer's submitted suggestions | `feedback.py:20` |
| `POST` | `/api/me/feedback/{feedback_id}/clarification` | `CurrentCustomer` | Reply to staff clarification question | `feedback.py:26` |

## 4. Restaurant Dashboard (`/api/restaurants/{restaurant_id}/*`, Tenant-Isolated)
All routes enforce `RestaurantAccess` (`ANY_MEMBER` = staff/manager/owner, `EDITORS` = manager/owner, `OWNERS` = owner). Non-members receive `404`.
- `GET /api/restaurants/{restaurant_id}` (`ANY_MEMBER`): Dashboard stats (`restaurants.py:110`)
- `PATCH /api/restaurants/{restaurant_id}` (`OWNERS`): Update restaurant details (`restaurants.py:135`)
- `GET /branches` (`ANY_MEMBER`), `POST /branches` (`OWNERS`), `PATCH /branches/{branch_id}` (`OWNERS`) (`restaurants.py:149-164`)
- `GET /team` (`ANY_MEMBER`), `POST /team` (`OWNERS`), `PATCH /team/{user_id}` (`OWNERS`), `DELETE /team/{user_id}` (`OWNERS`) (`restaurants.py:193-240`)
- `GET /menu` (`ANY_MEMBER`), `POST /menu` (`EDITORS`), `GET /menu/{item_id}` (`ANY_MEMBER`), `PATCH /menu/{item_id}` (`EDITORS`), `DELETE /menu/{item_id}` (`EDITORS`) (`restaurants.py:253-305`)
- `POST /menu/{item_id}/versions` (`EDITORS`), `POST /menu/{item_id}/versions/{version_id}/verify` (`EDITORS`) (`restaurants.py:314-327`)
- `POST /menu/ai-assist` (`EDITORS`): OpenRouter / deterministic recipe draft helper (`restaurants.py:351`)
- `POST /ingredients/check` (`ANY_MEMBER`): Suggest allergen codes for ingredient names (`restaurants.py:388`)
- `GET /feedback` (`ANY_MEMBER`), `POST /feedback/{feedback_id}/decision` (`EDITORS`) (`restaurants.py:402-414`)
- `GET /review-queue` (`ANY_MEMBER`), `POST /review-queue/{item_id}/decision` (`EDITORS`) (`review.py:105-116`)
- `GET /audit` (`EDITORS`): Restaurant audit log (`restaurants.py:427`)

## 5. Knowledge Base, Review Queue, Reviewer & Admin
- **Knowledge (`knowledge.py`)**:
  - `GET /api/knowledge/decision-matrix` (**Public**): Engine policy, rules, thresholds (`knowledge.py:45`)
  - `POST /api/knowledge/resolve` (`CurrentUser`): Stage-by-stage ingredient resolution (`knowledge.py:51`)
  - `GET /api/knowledge/regulatory` (`CurrentUser`): EU, US, IN regulatory lists (`knowledge.py:60`)
  - `GET /api/knowledge/summary`, `GET /concepts`, `GET /concepts/{slug}`, `GET /changes` (`CurrentAdmin`) (`knowledge.py:73-140`)
  - `POST /api/knowledge/proposals` (`CurrentAdmin`), `GET /proposals` (`CurrentReviewer`), `POST /proposals/{id}/decision` (`CurrentAdmin`) (`knowledge.py:169-184`)
  - `GET /api/knowledge/unresolved` (`CurrentReviewer`), `POST /unresolved/{id}` (`CurrentAdmin`) (`knowledge.py:203-213`)
- **Review & Sources (`review.py`)**:
  - `GET /api/review-queue`, `GET /api/review-queue/summary`, `POST /api/review-queue/{id}/decision` (`CurrentAdmin`) (`review.py:63-89`)
  - `GET /api/sources` (`CurrentAdmin`): Adapter health counters (`review.py:131`)
- **Reviewer & User Role Admin (`reviewer.py`)**:
  - `GET /api/reviewer/tasks` (`CurrentReviewer`: allows `reviewer` or `admin`) (`reviewer.py:39`)
  - `POST /api/reviewer/proposals/{id}/recommend`, `POST /api/reviewer/reports/{id}/recommend`, `POST /api/reviewer/contributions/{id}/recommend` (`CurrentReviewer`) (`reviewer.py:151-265`)
  - `GET /api/admin/users`, `PATCH /api/admin/users/{id}/role` (`CurrentAdmin`) (`reviewer.py:330-339`)
- **Admin Monitoring & Sites (`admin.py`)**:
  - `GET /api/admin/metrics`, `GET /api/admin/assessments`, `GET /api/admin/assessments/{id}`, `GET /api/admin/audit` (`CurrentAdmin`) (`admin.py:40-186`)
  - `GET /api/admin/manufacturer-sites`, `POST /api/admin/manufacturer-sites`, `DELETE /api/admin/manufacturer-sites/{id}` (`CurrentAdmin`) (`admin.py:209-232`)

## 6. Indian Platform (`indian_platform.py` — 25 endpoints)
- Public/Open: `GET /api/indian/ingredients`, `GET /api/indian/ingredients/{slug}`, `GET /api/indian/regions`, `GET /api/indian/dishes`, `GET /api/indian/dishes/{slug}`, `GET /api/indian/awareness`, `GET /api/indian/search`, `GET /api/public/passport/{raw_token}`.
- Authenticated (`CurrentUser` / `CurrentCustomer`): `POST /api/indian/hidden-detector`, `POST /api/indian/restaurant-questions`, `POST /GET /DELETE /api/indian/comparisons`, `GET /api/indian/learning/modules`, `POST /api/indian/learning/progress`, `GET/PUT /api/indian/passport`, `GET /api/indian/passport/pdf`, `POST/DELETE /api/indian/passport/share`, `GET /api/indian/history-insights`, `POST /api/indian/corrections`, `GET /api/indian/corrections/mine`.
- Admin (`CurrentAdmin`): `GET /api/admin/indian/corrections`, `POST /api/admin/indian/corrections/{id}/decision`, `POST /api/admin/indian/ingredients`.

## 7. Community Intelligence, Workflow B & Ingredient Images
- **Community (`community.py` — 24 HTTP + 1 WS)**:
  - `WS /api/ws` (JWT query param), `GET /api/community/restaurants/{rid}/dishes/{mid}/insights`, `GET /api/community/discovery`
  - Follows: `GET /api/community/follows`, `POST/DELETE /api/community/follows/restaurants/{rid}`, `POST/DELETE /api/community/follows/dishes/{mid}`
  - Reports (Workflow A): `POST /api/community/reports`, `GET /api/community/reports/mine`, `GET /api/community/restaurant/reports`, `POST /api/community/restaurant/reports/{id}/respond`, `PUT /api/community/restaurant/menu/{mid}/declaration`, `GET /api/community/restaurant/menu/{mid}/history`, `GET /api/community/restaurant/analytics`
  - Admin Moderation: `GET /api/community/admin/reports`, `POST /api/community/admin/reports/{id}/moderate`, `PUT /api/community/admin/restaurants/{rid}/menu/{mid}/declaration`, `GET /api/community/admin/audit`
  - Notifications: `GET /api/community/notifications`, `GET .../unread-count`, `POST .../{id}/read`, `POST .../read-all`, `GET/PUT .../preferences`
- **Community Sharing (`community_sharing.py` — 8 endpoints)**:
  - `POST /api/community/contributions`, `GET .../mine`, `GET .../match`, `GET .../{id}`, `PATCH .../{id}`, `POST .../{id}/withdraw`, `POST .../{id}/react`, `POST /api/community/admin/contributions/{id}/moderate`
- **Ingredient Images (`ingredient_images.py` — 8 endpoints)**:
  - Public/Cached: `GET /api/ingredient-images/fallback/{category}`, `GET /api/ingredient-images/file/{image_id}`, `GET /api/ingredient-images/lookup`, `POST /api/ingredient-images/batch`
  - Admin: `GET /api/admin/ingredient-images`, `POST .../rediscover`, `POST .../upload`, `DELETE .../{image_id}`
