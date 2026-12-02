# AllergyGuard Demo Environment Audit (Phase 1)

**Date:** 2026-12-02  
**Repository:** `C:\sem5\edi\AllergyGuard`

---

## 1. Existing Demo Seeding & Configuration

- **Trigger:** `SEED_DEMO_DATA=true` in `backend/app/core/config.py`, invoked by `init_db()` in `backend/app/db/init_db.py`.
- **Gap:** `init_db.py` does not currently block `seed_demo()` when `environment == "production"`.
- **Existing Demo Accounts (`backend/app/seed/seed.py`):**
  1. `customer@demo.allergyguard.app` / `Demo1234!` (`UserRole.customer`, `milk` + `peanuts` allergies)
  2. `owner@demo.allergyguard.app` / `Demo1234!` (`UserRole.restaurant`, owner of `Spice Route Kitchen`)
  3. `admin@demo.allergyguard.app` / `Demo1234!` (`UserRole.admin`, Knowledge Admin)
  4. `reviewer@demo.allergyguard.app` / `Demo1234!` (`UserRole.admin`, Knowledge Reviewer)
- **Existing Demo Restaurant Data:** Only `Spice Route Kitchen` (1 branch: `Downtown`), 3 dishes (`Butter Chicken`, `Chana Masala`, `Vegetable Samosa`).

---

## 2. Gaps Identified for Full Project Review

| Area | Current Demo State | Required for Project Review |
| :--- | :--- | :--- |
| **Demo Customers** | 1 customer (`milk`, `peanuts`) | 6+ distinct demo customers (`milk`, `peanuts`, `milk+peanuts`, `gluten`, `soy`, multiple, none) |
| **Demo Restaurants & Dishes** | 1 restaurant, 3 dishes | Keep `Spice Route Kitchen` + add 2 more restaurants (`Green Leaf Bistro`, `Bombay Bakehouse`) with 14+ dishes including incomplete & cross-contact cases |
| **Past Checks (`assessments`)** | 0 records | Seed realistic historical checks across `PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, `NOT_LISTED_IN_VERIFIED_RECORDS` |
| **Community Reports & Responses** | 0 records | Seed 12+ reports across all workflow statuses (`SUBMITTED`, `UNDER_REVIEW`, `RESTAURANT_RESPONDED`, `CORRECTION_PROPOSED`, `ADMIN_REVIEW_REQUIRED`, `APPROVED`, `REJECTED`, `DISPUTED`, `RESOLVED`) |
| **Follows & Notifications** | 0 records | Seed `UserRestaurantFollow`, `UserDishFollow`, `NotificationPreference`, and `Notification` rows for customers, restaurant, and admin |
| **Audit Logs, Review Queue & Knowledge Proposals** | 0 demo records | Seed `AuditRecord`, `ReviewItem`, and `KnowledgeProposal` (pending & reviewed) for Admin & Reviewer |
| **Demo Mode Banner** | None | Add subtle `DEMO ENVIRONMENT · Sample data` indicator in frontend `TopBar` + `/api/health` `demo_mode` flag |
