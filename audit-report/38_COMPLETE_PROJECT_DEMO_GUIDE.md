# Complete Project Demo Guide

**Date:** 2026-12-02  
**Demo Mode Flag:** `SEED_DEMO_DATA=true` (refused automatically when `ENVIRONMENT=production`).  
**Visual Indicator:** Top bar displays `DEMO ENVIRONMENT · Sample data` whenever demo mode is active.

---

## 1. Demo Account Credentials (All passwords: `Demo1234!`)

### Primary Review Accounts (Preserved)
| Role | Email | Password | Profile / Scope |
| :--- | :--- | :--- | :--- |
| **Customer** | `customer@demo.allergyguard.app` | `Demo1234!` | Milk & Peanuts allergies; follows Spice Route Kitchen & Paneer Butter Masala |
| **Restaurant Owner** | `owner@demo.allergyguard.app` | `Demo1234!` | Owner of **Spice Route Kitchen** (Downtown & Indiranagar branches) |
| **Knowledge Admin** | `admin@demo.allergyguard.app` | `Demo1234!` | Full platform admin, moderation, audit trail |
| **Knowledge Reviewer** | `reviewer@demo.allergyguard.app` | `Demo1234!` | Four-eyes knowledge review & approval |

### Additional Fictional Demo Accounts (Multi-User & Isolation Testing)
| Role | Email | Password | Profile / Scope |
| :--- | :--- | :--- | :--- |
| Customer 2 | `customer2@demo.allergyguard.app` | `Demo1234!` | Milk allergy |
| Customer 3 | `customer3@demo.allergyguard.app` | `Demo1234!` | Peanut allergy |
| Customer 4 | `customer4@demo.allergyguard.app` | `Demo1234!` | Gluten allergy |
| Customer 5 | `customer5@demo.allergyguard.app` | `Demo1234!` | Soy allergy |
| Customer 6 | `customer6@demo.allergyguard.app` | `Demo1234!` | Milk, Peanuts, Tree nuts, Sesame |
| Customer 7 | `customer7@demo.allergyguard.app` | `Demo1234!` | No recorded allergies |
| Owner 2 | `owner2@demo.allergyguard.app` | `Demo1234!` | Owner of **Green Leaf Bistro** (Koramangala) |
| Owner 3 | `owner3@demo.allergyguard.app` | `Demo1234!` | Owner of **Bombay Bakehouse** (Bandra West) |

---

## 2. Seeded Restaurants & Dishes (15 Fictional Dishes)

- **Spice Route Kitchen** (`owner@demo.allergyguard.app`): `Butter Chicken`, `Chana Masala`, `Vegetable Samosa`, `Paneer Butter Masala`, `Vegetable Biryani`, `Dal Tadka`, `Peanut Chaat`, `Mango Lassi`.
- **Green Leaf Bistro** (`owner2@demo.allergyguard.app`): `Grilled Sandwich`, `Tofu Stir-Fry`, `Herb Garden Soup` *(incomplete/unverified example)*, `Quinoa Harvest Bowl` *(documented tree-nut cross-contact)*.
- **Bombay Bakehouse** (`owner3@demo.allergyguard.app`): `Chocolate Brownie` *(milk, eggs, gluten + possible tree-nut cross-contact)*, `Whole Wheat Croissant`, `Almond Biscotti`.

---

## 3. Step-by-Step Demonstration Script

1. **Customer Walkthrough (`customer@demo.allergyguard.app`)**:
   - Inspect `/profile` (Milk & Peanuts), `/history` (past checks covering `PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, `NOT_LISTED_IN_VERIFIED_RECORDS`), `/check/text` (test `"sodium caseinate, whey powder, E322"` to show NER + ontology), `/community` (view Paneer Butter Masala insights, follow/unfollow, submit a new experience), and Notification Bell.
2. **Restaurant Owner Walkthrough (`owner@demo.allergyguard.app`)**:
   - Open `/dashboard/menu` to view Spice Route Kitchen's 8 dishes; open `/dashboard/community` to see incoming reports, feedback analytics, and respond/propose a correction on a `SUBMITTED` report.
3. **Knowledge Reviewer & Admin Walkthrough (`reviewer@...` & `admin@...`)**:
   - Log in as `reviewer@demo.allergyguard.app` -> `/admin/review` to inspect pending `KnowledgeProposal` (`khoya` milk alias) and `ReviewItem`.
   - Log in as `admin@demo.allergyguard.app` -> `/admin/community` to approve the restaurant's proposed correction and inspect the `AuditRecord` trail.
4. **External APIs**:
   - Claude RAG explanations & Vision product recognition activate automatically when `ANTHROPIC_API_KEY` is configured in `.env`; without it, AllergyGuard uses the deterministic template explanation cleanly.
