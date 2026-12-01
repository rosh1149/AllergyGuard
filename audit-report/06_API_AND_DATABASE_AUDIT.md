# 06 — Database & API Audit

## 1. Database Schema & Persistence Audit (29 Tables)
Managed by SQLAlchemy 2.1 (`backend/app/models/`) and Alembic (`backend/migrations/versions/0001_baseline_schema.py`, `0002_assessment_kind_index.py`).

### Table Inventory
| Domain | Tables | Key Relationships & Constraints | Used By |
|---|---|---|---|
| **Users & Profiles** | `users`, `customer_allergies`, `customer_custom_allergies` | `users.email` unique index; `UniqueConstraint(user_id, allergen_id)` & `(user_id, term)`; `CASCADE` on user delete, `RESTRICT` on allergen delete | Auth, Profile, Engine, Account export/delete |
| **Allergens** | `allergens`, `allergen_terms` | `allergens.code` unique; `UniqueConstraint(allergen_id, term, kind)` | Sign-up, Allergens API, Engine KB |
| **Restaurants & Menus** | `restaurants`, `restaurant_memberships`, `branches`, `menu_items`, `recipe_versions`, `ingredient_records`, `allergen_records`, `cross_contact_records` | `restaurants.slug` unique; `UniqueConstraint(user_id, restaurant_id)`; `UniqueConstraint(menu_item_id, version_number)`; `menu_items.restaurant_id` denormalized for tenant filtering; `cross_contact_records` separate from `allergen_records` | Restaurant Dashboard, Public Directory, Restaurant Pipeline |
| **Feedback & Audit** | `feedback_suggestions`, `audit_records` | `feedback_suggestions` links to `restaurant`, `branch`, `menu_item`, `recipe_version`, `resulting_recipe_version`, `customer` (`SET NULL` on user delete) | Customer Feedback, Dashboard Feedback, Admin/Restaurant Audit |
| **Knowledge Layer** | `knowledge_versions`, `ingredient_concepts`, `concept_aliases`, `concept_relations`, `allergen_hierarchy`, `regulatory_lists`, `regulatory_entries`, `knowledge_proposals`, `knowledge_changes`, `unresolved_ingredients` | `ingredient_concepts.slug` unique; `UniqueConstraint(concept_id, alias)`; `UniqueConstraint(child_id, parent_id)`; `UniqueConstraint(jurisdiction, version)`; `UniqueConstraint(list_id, allergen_id)`; `unresolved_ingredients.text` unique | Knowledge API, Four-eyes Proposals, Engine KB |
| **Evidence & Review** | `product_snapshots`, `assessments`, `manufacturer_sites`, `review_items` | `UniqueConstraint(barcode, source, content_hash)` on `product_snapshots`; `Index(ix_assessments_kind_created_at)` (migration 0002); `UniqueConstraint(brand, domain)` on `manufacturer_sites` | Packaged Pipeline, History, Admin Traces & Metrics, Review Queue |

### Migration & Integrity Findings
- **Migrations (`app/db/migrate.py`):** Transactional (`with engine.begin()`), supports empty DBs (`created`), existing Alembic DBs (`upgraded`), and legacy `create_all` DBs (`adopted` via `upgrade_schema_on` + `stamp("0001")`). Verified running cleanly on `allergyguard-db-1` (PostgreSQL 16).
- **Test DB Safety (`tests/conftest.py`):** Refuses to run unless `DATABASE_URL` / `TEST_DATABASE_URL` ends with `_test`.
- **Minor Observation:** `assessments` stores `result` and `sources` as JSON snapshots, preserving historical evidence even if `recipe_versions` or `knowledge_versions` later advance; `outdated` is computed dynamically in `history.py`.

## 2. Complete API Inventory & Live Verification

| Method | Endpoint | Auth / Role | Purpose | Live Status |
|---|---|---|---|---|
| `GET` | `/api/health` | Public | DB connectivity check (`SELECT 1`) | **PASS** (`200`, 90 ms) |
| `GET` | `/api/allergens` | Public | List allergens (optional `?jurisdiction=US/EU/IN`) | **PASS** (`200`: 15 total, 9 US) |
| `POST` | `/api/auth/register/customer` | Public | Customer sign-up + required allergy profile | **NOT VERIFIED** (Tested in `test_foundation.py`; avoided mutating live DB) |
| `POST` | `/api/auth/register/restaurant` | Public | Restaurant owner + restaurant + first branch sign-up | **NOT VERIFIED** (Tested in `test_foundation.py`) |
| `POST` | `/api/auth/login` | Public (throttled) | Issue HS256 JWT (24h expiry) | **PASS** (`200` for customer, owner, admin) |
| `GET` | `/api/auth/me` | Any signed-in | Current user info | **PASS** (Verified via auth flow) |
| `GET/PUT` | `/api/me/allergy-profile` | Customer | Read/update standard + custom allergies | **PASS** (`GET 200`; `401` unauth; `403` owner) |
| `POST` | `/api/analyze/text` | Customer | Analyze pasted ingredient text | **PASS** (`200`, 38–94 ms, all 4 outcomes verified) |
| `POST` | `/api/analyze/packaged` | Customer | Analyze photos / barcode / product name | **PASS** (`200` on invalid & valid barcode `5000159407236`) |
| `POST` | `/api/analyze/restaurant` | Customer | Analyze restaurant dish (registered or unregistered) | **PASS** (`200` on registered `menu_item_id=1`; `422` on empty) |
| `GET` | `/api/me/assessments`, `/count`, `/{id}` | Customer | List/count/view stored assessments (`outdated` flag) | **PASS** (`200`, 5+ records) |
| `DELETE` | `/api/me/assessments/{id}` | Customer | Delete stored assessment | **NOT VERIFIED** (Avoided destructive delete) |
| `GET/DELETE` | `/api/me/export`, `/api/me` | Customer | GDPR-style data export & password-confirmed deletion | **NOT VERIFIED** (Avoided destructive delete) |
| `POST/GET` | `/api/feedback`, `/api/me/feedback`, `/clarification` | Customer | Submit feedback, view status, answer staff question | **NOT VERIFIED** (Tested in `test_feedback.py` & `test_step_d.py`) |
| `GET` | `/api/public/restaurants`, `.../branches/{bid}/menu` | Any signed-in | Public restaurant directory & dish names (no recipes) | **PASS** (`200`, Spice Route Kitchen, 3 items) |
| `GET/PATCH` | `/api/restaurants/{rid}`, `/branches`, `/team`, `/menu`, `/versions`, `/ingredients/check`, `/feedback`, `/review-queue`, `/audit` | Restaurant Member (role-checked) | Full restaurant dashboard API | **PASS** (`GET ""`, `/menu`, `/feedback`, `/review-queue`, `/audit` all `200` for owner; `404` for non-members) |
| `GET` | `/api/knowledge/decision-matrix` | **CurrentUser** (Doc claims Public!) | Published `SOURCE_POLICY`, rules R1–R6, thresholds | **FAIL** (Returns `401` unauthenticated; `200` when signed in — contradicts `SECURITY.md` line 66–67) |
| `POST/GET` | `/api/knowledge/resolve`, `/regulatory` | Any signed-in | Ingredient resolution breakdown & regional lists | **PASS** (`/regulatory` `200`) |
| `GET/POST` | `/api/knowledge/summary`, `/concepts`, `/proposals`, `/changes`, `/unresolved` | Admin | Knowledge base inspection & four-eyes maintenance | **PASS** (`/summary` `200`) |
| `GET/POST` | `/api/review-queue`, `/summary`, `/{id}/decision` | Admin | Platform uncertain-input review queue | **PASS** (`/summary` `200`) |
| `GET` | `/api/sources` | Admin | Source adapter registration & health counters | **PASS** (`200`) |
| `GET/POST/DEL` | `/api/admin/metrics`, `/assessments`, `/audit`, `/manufacturer-sites` | Admin | Monitoring, PII-free traces, audit log, approved domains | **PASS** (`/metrics`, `/assessments`, `/audit` `200`; `403` for owner) |
