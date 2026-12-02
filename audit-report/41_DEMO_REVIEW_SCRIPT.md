# AllergyGuard — 15–20 Minute College Project Demo Script

**Live URL:** `http://localhost:8080`  
**Demo Password (all demo accounts):** `Demo1234!`  

---

## Pre-Demo Checklist (2 minutes before review)
1. Confirm Docker Compose is running: `docker compose ps` (`db`, `backend`, `frontend` Up).
2. Confirm health check: `http://localhost:8080/api/health` returns `{"status":"ok","database":"ok"}`.
3. Keep this account cheat sheet handy:
   - **Customer 1:** `customer@demo.allergyguard.app` (`Demo Customer`)
   - **Customer 2:** `customer2@demo.allergyguard.app` (`Aarav Kulkarni` — Milk allergy)
   - **Restaurant Owner 1:** `owner@demo.allergyguard.app` (`Spice Route Kitchen`)
   - **Knowledge Admin:** `admin@demo.allergyguard.app` (`Knowledge Admin`)
   - **Knowledge Reviewer:** `reviewer@demo.allergyguard.app` (`Knowledge Reviewer`)

---

## Minute 0–3: Problem Statement & Customer Screening (Customer 1)
- **Account:** Log in as `customer@demo.allergyguard.app` / `Demo1234!`.
- **Pages & Actions:**
  1. **Customer Dashboard (`/`) & My Allergies (`/profile`):** Show saved allergen profile and explain how AllergyGuard tailors every check to the user's profile.
  2. **Text / Packaged Check (`/check/text`):** Click one quick example (e.g., *Indian snack / masala*) and run a check.
     - *Expected Result:* Clear outcome (`PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, or `NOT_LISTED_IN_VERIFIED_RECORDS`).
     - *Concept to Explain:* Why the system says **"Not listed in verified records"** instead of **"Safe"** (deterministic safety semantics + `SOURCE_POLICY` rules).
  3. **Past Checks (`/history`):** Show check history and outcome breakdown.
     - *Concept to Explain:* Historical assessments are immutable snapshots; future menu edits never silently rewrite past checks.

---

## Minute 3–7: Restaurant Dish Check & Community Report (Customer 1)
- **Pages & Actions:**
  1. **Restaurant Check (`/check/restaurant`):** Select `Spice Route Kitchen` -> `Indiranagar` (or `Downtown`) -> pick a dish (e.g., `Butter Chicken` or `Vegetable Biryani`).
     - *Expected Result:* Shows verified ingredients, declared allergens, and cross-contact warnings.
  2. **Community Intelligence (`/community`):**
     - Point out the **NotificationBell** in the header (`Real-time sync: connected` via WebSocket `/api/ws`).
     - Open a dish (e.g., `Vegetable Biryani` -> `View Insights & Report`).
     - Submit a new community report: pick `Cross-contact precautions unclear`, check consent & allergen context, enter a short note (e.g., *"Asked about shared cashew garnish station"*), and submit.
     - *Expected Result:* Report appears immediately with status `SUBMITTED`.
     - *Concept to Explain:* Unverified customer reports **never** automatically alter verified allergen declarations (`customer_suggestion` has `shows_present=False, supports_absence=False`).

---

## Minute 7–11: Restaurant Response & Correction Proposal (Restaurant Owner)
- **Sign out** of Customer 1 and log in as `owner@demo.allergyguard.app` / `Demo1234!`.
- **Pages & Actions:**
  1. **Restaurant Dashboard (`/dashboard`) & Menu (`/dashboard/menu`):** Show `Spice Route Kitchen`'s `8` dishes, `2` branches (`Downtown`, `Indiranagar`), and versioned recipes.
  2. **Community Reports (`/dashboard/community`):**
     - Open the newly submitted Customer 1 report and submit a **Clarify cross-contact precautions** response (`RESTAURANT_RESPONDED`).
     - Optionally demonstrate **Propose ingredient/allergen correction (requires Admin approval)** on a report (`CORRECTION_PROPOSED`).
     - *Concept to Explain:* Multi-tenant RBAC isolation (Owner 1 cannot access Owner 2's `Green Leaf Bistro` or Owner 3's `Bombay Bakehouse`) and separation between restaurant responses and admin-approved declaration updates.

---

## Minute 11–15: Four-Eyes Knowledge Governance & Moderation (Admin)
- **Sign out** of Owner 1 and log in as `admin@demo.allergyguard.app` / `Demo1234!`.
- **Pages & Actions:**
  1. **Knowledge Base (`/admin/knowledge`):** Show `209 Concepts`, `586 Names`, `173 Relations`, and Proposal `#1` (`"khoya" means milk`).
     - *Concept to Explain:* Four-eyes governance—an admin who proposes a knowledge change cannot self-approve it; `reviewer@demo.allergyguard.app` must review it.
  2. **Indian KB & Corrections (`/admin/indian`):** Show regional Indian alias handling (e.g., `besan`, `hing`).
  3. **Moderation Queue (`/admin/community`):**
     - Approve the customer report / restaurant response (and any proposed correction).
     - Scroll to **Recent Audit Trail** (and `/admin/audit`) to show immutable actor + action logging (`admin_moderation_approve`).

---

## Minute 15–18: Real-Time Loop Closure (Customer 2)
- **Sign out** of Admin and log in as `customer2@demo.allergyguard.app` / `Demo1234!` (`Aarav Kulkarni`, Milk allergy).
- **Pages & Actions:**
  1. Point out the **NotificationBell** unread badge and notifications.
  2. Open **Community Intelligence (`/community`)**: show the `APPROVED` report, restaurant response, and updated dish version (e.g., `Paneer Butter Masala` `Version 2`).
  3. *Closing Summary:* Emphasize PostgreSQL persistence, Alembic migrations (`0005`), WebSocket real-time sync, and `ENVIRONMENT=production` seeding protection.

---

## Feature Verification Status for Q&A Transparency
- **VERIFIED (Live UI + DB):** All 12 demo logins, RBAC & cross-owner isolation, Text/Restaurant checks, Community report -> Owner response -> Admin moderation -> Customer 2 notifications & audit trail, Knowledge Proposal `#1` display, PostgreSQL idempotent seeding, production guard.
- **PARTIALLY VERIFIED:** Full `pytest` suite (**459 passed, 18 failed**, 1 stale test file excluded); Safety evaluation gate (**50/52 passed**, `synonyms.precision = 0.9783`).
- **NOT VERIFIED IN THIS LIVE UI PASS:** Live camera/OCR photo upload in the browser UI.
