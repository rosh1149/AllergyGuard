# 07 — Database and Knowledge Model

## 1. Schema Overview
- **Database Engine:** PostgreSQL 16 (`psycopg[binary] 3.3.6`, SQLAlchemy `2.1.6`)
- **Total Tables:** **48** SQLAlchemy models across 8 files in `backend/app/models/`.
- **Migrations:** **8** Alembic revisions in `backend/migrations/versions/` (`0001` through `0008`), applied transactionally at startup via `app.db.migrate.migrate(engine)`. Older pre-Alembic databases are safely adopted (`0001` baseline stamp if tables exist).

### Alembic Migration History
| Revision | File | Scope |
|---|---|---|
| `0001` | `0001_baseline_schema.py` | Core users, allergens, restaurants, recipes, knowledge, evidence, feedback, review |
| `0002` | `0002_assessment_kind_index.py` | Index `ix_assessments_kind_created_at` |
| `0003` | `0003_branch_coordinates.py` | `branches.latitude`, `branches.longitude` |
| `0004` | `0004_indian_allergen_platform.py` | 8 Indian platform tables (`indian_ingredients`, `indian_dishes`, `product_comparisons`, `learning_progress`, `allergy_passports`, `passport_share_tokens`, `community_corrections`, `allergen_awareness_cards`) |
| `0005` | `0005_community_intelligence.py` | Community reports, responses, moderation, notifications, follows, domain events, `RecipeVersion`/`AuditRecord` extensions |
| `0006` | `0006_ingredient_images.py` | `ingredient_images` table |
| `0007` | `0007_role_separation_and_community_sharing.py` | `reviewer` role enum, reviewer recommendation columns, `community_contributions`, `community_confirmations` |
| `0008` | `0008_sync_indexes.py` | Syncs remaining indexes with SQLAlchemy models |

## 2. Entity-Relationship Diagram (Core & Domain Groups)

```mermaid
erDiagram
  users ||--o{ customer_allergies : declares
  users ||--o{ customer_custom_allergies : declares
  users ||--o{ restaurant_memberships : belongs_to
  users ||--o{ assessments : runs
  users ||--o| allergy_passports : owns
  allergy_passports ||--o{ passport_share_tokens : shares

  allergens ||--o{ allergen_terms : has_synonyms_exclusions
  allergens ||--o{ customer_allergies : referenced_by
  allergens ||--o{ allergen_hierarchy : child_parent
  allergens ||--o{ regulatory_entries : listed_in
  regulatory_lists ||--o{ regulatory_entries : contains

  restaurants ||--o{ restaurant_memberships : has_staff
  restaurants ||--o{ branches : operates
  branches ||--o{ menu_items : serves
  menu_items ||--o{ recipe_versions : versioned_by
  recipe_versions ||--o{ ingredient_records : lists
  recipe_versions ||--o{ allergen_records : declares
  recipe_versions ||--o{ cross_contact_records : warns

  ingredient_concepts ||--o{ concept_aliases : named_by
  ingredient_concepts ||--o{ concept_relations : subject_object
  ingredient_concepts ||--o{ unresolved_ingredients : resolves
  knowledge_proposals ||--o{ knowledge_changes : produces

  product_snapshots ||--o{ assessments : linked_to
  recipe_versions ||--o{ assessments : linked_to

  community_reports ||--o{ restaurant_report_responses : answered_by
  community_reports ||--o{ moderation_decisions : moderated_by
  community_contributions ||--o{ community_confirmations : reacted_by
```

## 3. Complete Table Inventory (48 Tables)
1. **Identity & Allergies (5):** `users`, `customer_allergies`, `customer_custom_allergies`, `allergens`, `allergen_terms`.
2. **Restaurants & Recipes (8):** `restaurants`, `restaurant_memberships`, `branches`, `menu_items`, `recipe_versions`, `ingredient_records`, `allergen_records`, `cross_contact_records`.
3. **Knowledge Layer & Governance (10):** `knowledge_versions`, `ingredient_concepts`, `concept_aliases`, `concept_relations`, `allergen_hierarchy`, `regulatory_lists`, `regulatory_entries`, `knowledge_proposals`, `knowledge_changes`, `unresolved_ingredients`.
4. **Evidence, Assessments & Monitoring (6):** `product_snapshots`, `assessments`, `manufacturer_sites`, `feedback_suggestions`, `audit_records`, `review_items`.
5. **Indian Platform (8):** `indian_ingredients`, `indian_dishes`, `product_comparisons`, `learning_progress`, `allergy_passports`, `passport_share_tokens`, `community_corrections`, `allergen_awareness_cards`.
6. **Community Intelligence & Realtime (10):** `community_reports`, `restaurant_report_responses`, `moderation_decisions`, `notifications`, `notification_preferences`, `user_restaurant_follows`, `user_dish_follows`, `domain_events`, `community_contributions`, `community_confirmations`.
7. **Ingredient Images (1):** `ingredient_images`.

## 4. Seeded Knowledge Base Counts (Verified from `backend/app/seed/`)
- **Allergens (`allergen_data.py`):** **15** (14 EU FIC Annex II + `wheat` as US-distinct child of `gluten`).
- **Ingredient Concepts (`concept_data.py`):** **209** concepts across 8 `ConceptType`s (`food_source`, `ingredient`, `derivative`, `protein`, `allergen_substance`, `additive`, `prepared_food`, `general_term`).
- **Concept Relations (`concept_data.py`):** **173** directed typed relations.
- **FoodOn Mappings (`foodon_mappings.json`):** **93** verified mappings (FoodOn commit `cd73540`, `2026-09-20`), **3** excluded false-matches (e.g., `kiwi` bird), **24** alias-only review candidates.
- **Spelling Variants (`spelling_data.py`):** **68** reviewed regional/misspelling pairs.
- **Indian Platform (`indian_seed.py`, `learning_data.py`):** **28** Indian ingredients, **31** regional Indian dishes, **15** allergen awareness cards, **10** learning modules.
- **Regulatory Lists (`regulatory_data.py`):** `EU` (1169/2011 Annex II, `curated`), `US` (FALCPA/FASTER, `curated`), `IN` (FSSAI Labelling & Display Regulations 2020, **`unverified`**).
