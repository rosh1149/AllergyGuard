# Demo Data Seeding & Verification Report

**Date:** 2026-12-02  
**Verification Test:** `backend/tests/test_demo_seeding.py`

---

## 1. Verified Database Record Counts (Measured)

| Table | Verified Count |
| :--- | :---: |
| `users` (demo accounts) | 12 |
| `allergens` | 15 |
| `restaurants` | 3 |
| `branches` | 4 |
| `menu_items` | 15 |
| `recipe_versions` | 15 |
| `ingredient_records` | 64 |
| `assessments` (past checks) | 5 |
| `community_reports` | 10 |
| `restaurant_report_responses` | 8 |
| `moderation_decisions` | 4 |
| `notifications` | 6 |
| `user_restaurant_follows` | 2 |
| `user_dish_follows` | 2 |
| `audit_records` | 1 |
| `knowledge_proposals` | 1 |
| `review_items` | 1 |

---

## 2. Verification Results

- **Idempotency Test:** Running `seed_demo(db)` twice in succession produced **exact identical row counts** across all 17 tables (`0` duplicates).
- **Production Safety Guard:** Calling `seed_demo(db)` when `ENVIRONMENT=production` raised `RuntimeError("Refusing to seed demo data when ENVIRONMENT=production.")`.
- **Login Credential Verification:** Verified `verify_password("Demo1234!", user.password_hash)` succeeds for `customer`, `owner`, `admin`, `reviewer`, `customer2`, `owner2`, and `owner3`.
- **E2E Cross-Role + WebSocket Verification:** `test_community_intelligence_e2e.py` (**2/2 passed**).
- **52-Check Safety Gate & Frontend Build:** `python -m app.evaluation` (**52/52 passed**) and `npm run build` (**passed**, 0 TypeScript/Vite errors).
