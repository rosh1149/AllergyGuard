# Demo Form and Field Coverage Inventory

**Date:** 2026-12-02  
**Project:** `C:\sem5\edi\AllergyGuard`

| Form / Surface | Key Fields | Required / Optional | Validation & Persistence | Role Allowed |
| :--- | :--- | :--- | :--- | :--- |
| **Login / Registration** | `email`, `password`, `full_name`, `role` | `email`, `password` required | Valid email, bcrypt hash, JWT issued | Guest |
| **Allergy Profile** | `allergen_codes[]`, `custom_terms[]` | Optional (can be empty) | Validated against `allergens` table; persisted in `customer_allergies` | Customer |
| **Packaged Food Check** | `images[]`, `barcode` | Image(s) required | JPEG/PNG/WebP <= 10MB, Tesseract OCR + Open Food Facts | Customer |
| **Text Ingredient Check** | `ingredients_text`, `title` | `ingredients_text` required | Normalized + NER + semantic + ontology -> `assessments` | Customer |
| **Restaurant Check** | `restaurant_id`, `branch_id`, `menu_item_id` | `restaurant_id`, `menu_item_id` required | Uses current `RecipeVersion` -> `assessments` | Customer |
| **Community Experience Report** | `restaurant_id`, `menu_item_id`, `category`, `experience_summary`, `disclosed_ingredients`, `written_feedback`, `rating`, `is_public`, `share_allergen_context`, `consent_accepted` | `restaurant_id`, `menu_item_id`, `category`, `experience_summary`, `consent_accepted=true` required | 24h duplicate hash check, MIME/5MB evidence check -> `community_reports` | Customer |
| **Dish Declaration Editor** | `ingredients[]` (`name`, `quantity_label`, `notes`), `allergen_codes[]`, `cross_contacts[]`, `preparation_notes`, `supplier_info`, `change_note`, `expected_version` | `change_note` required | Optimistic concurrency (`409` on stale `expected_version`) -> immutable `recipe_versions` | Restaurant Manager/Owner, Admin |
| **Restaurant Report Response** | `action_type`, `response_text`, `proposed_ingredients[]`, `proposed_allergens[]` | `action_type`, `response_text` required | Validated `VALID_REPORT_TRANSITIONS` -> `restaurant_report_responses` | Restaurant Manager/Owner |
| **Admin Moderation** | `decision`, `notes`, `flag_reason` | `decision`, `notes` required | Validated `VALID_REPORT_TRANSITIONS` -> `moderation_decisions` + `audit_records` | Admin |
| **Knowledge Review Proposal** | `kind`, `payload`, `reason`, `source` | `kind`, `payload` required | Four-eyes approval (`KnowledgeReviewer`) -> `knowledge_proposals` | Admin / Reviewer |
| **Notification Preferences** | `in_app_enabled`, `menu_updates_enabled`, `report_updates_enabled`, `moderation_alerts_enabled`, `followed_only` | Booleans | Persisted in `notification_preferences` | Any Authenticated User |
