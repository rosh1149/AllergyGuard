# 02 — Complete Feature Inventory

Every feature identified across the AllergyGuard repository (`60e820e`) is assigned a unique ID (`AG-*`), one primary **Implementation Status**, and one **Verification Status**.

## Summary Counts
- **Total Features Identified:** **78**
- **By Implementation Status:**
  - `FULLY_IMPLEMENTED`: **58**
  - `PARTIALLY_IMPLEMENTED`: **8**
  - `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT`: **10**
  - `DEPRECATED_OR_REPLACED`: **2**
- **By Verification Status:**
  - `Historical test result only`: **32**
  - `Unit test verified`: **13**
  - `Static source inspection only`: **11**
  - `Mock tested only`: **10**
  - `Runtime verified`: **10**
  - `Not tested`: **2**

## A. Authentication & User Management (10)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-AUTH-001` | Customer Registration + Required Allergy Profile | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/auth.py:register_customer`, `services/users.py`, `pages/Auth.tsx`, `test_security.py` |
| `AG-AUTH-002` | Restaurant Owner Registration | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/auth.py:register_restaurant`, `services/users.py:create_restaurant_owner`, `pages/Auth.tsx` |
| `AG-AUTH-003` | JWT HS256 Login & Brittle-Force Lockout | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/auth.py:login`, `core/security.py`, `core/throttle.py` (5 fails / 15m, per-process) |
| `AG-AUTH-004` | Stateless Logout & Token Non-Revocation | `PARTIALLY_IMPLEMENTED` | `Static source inspection only` | `auth/AuthContext.tsx:logout` clears localStorage; `core/security.py` has no server-side revocation |
| `AG-AUTH-005` | Allergy Profile Editing & Custom Allergens | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/profile.py`, `models/user.py`, `pages/customer/Profile.tsx` |
| `AG-AUTH-006` | Role-Based Access Control (4 User Roles) | `FULLY_IMPLEMENTED` | `Unit test verified` | `api/deps.py` (`customer`, `restaurant`, `reviewer`, `admin`), `test_role_separation_workflows_pdf.py` |
| `AG-AUTH-007` | Restaurant Tenant Isolation & 404 Non-Member Masking | `FULLY_IMPLEMENTED` | `Historical test result only` | `api/deps.py:RestaurantAccess` (`ANY_MEMBER`, `EDITORS`, `OWNERS`), `test_step_e.py` |
| `AG-AUTH-008` | Account Deletion (Password-Confirmed) | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/account.py:delete_my_account` (preserves restaurant feedback anonymized) |
| `AG-AUTH-009` | Personal Data Export (`/api/me/export`) | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/account.py:export_my_data`, `test_location.py` |
| `AG-AUTH-010` | Admin User Role Management | `FULLY_IMPLEMENTED` | `Unit test verified` | `routes/reviewer.py:admin_list_users`, `admin_update_user_role`, `test_role_separation_workflows_pdf.py` |

## B. Packaged-Food Analysis (12)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-PKG-001` | Barcode Decoding (0°/90°/270° + GTIN Check) | `FULLY_IMPLEMENTED` | `Unit test verified` | `packaged/barcode.py:scan_image_barcodes`, `valid_gtin`, `test_packaged_parallel_pipeline.py` |
| `AG-PKG-002` | Manual Barcode & Product Name Search | `FULLY_IMPLEMENTED` | `Mock tested only` | `routes/packaged.py`, `packaged/orchestrator.py`, `packaged/identity.py` |
| `AG-PKG-003` | Multi-Photo Upload Validation & Bomb Protection | `FULLY_IMPLEMENTED` | `Unit test verified` | `packaged/images.py:load_image`, `routes/packaged.py:load_uploads` (<=3, 10MB, 60MP) |
| `AG-PKG-004` | SHA-256 Photo Deduplication & Idempotency-Key | `FULLY_IMPLEMENTED` | `Unit test verified` | `packaged/images.py:deduplicate_loaded_images`, `routes/packaged.py:_IDEMPOTENCY_CACHE`, `test_ocr_and_dedup.py` |
| `AG-PKG-005` | Parallel-First Async Orchestrator | `FULLY_IMPLEMENTED` | `Unit test verified` | `packaged/orchestrator.py:orchestrate_packaged_processing`, `test_packaged_parallel_pipeline.py` |
| `AG-PKG-006` | Tesseract OCR & Ingredient-Section Extraction | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `packaged/ocr.py:run_ocr_with_provenance` (requires `tesseract` binary; absent on Windows audit host) |
| `AG-PKG-007` | Open Food Facts Adapter + Cache + Circuit Breaker | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `packaged/off.py`, `sources/open_food_facts.py` (requires network access to `world.openfoodfacts.org`) |
| `AG-PKG-008` | Product Snapshots & Reformulation Detection | `FULLY_IMPLEMENTED` | `Historical test result only` | `packaged/snapshots.py`, `models/evidence.py:ProductSnapshot`, `routes/history.py:_outdated` |
| `AG-PKG-009` | Approved Manufacturer Site Evidence | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `sources/web.py:ManufacturerPageAdapter`, `models/evidence.py:ManufacturerSite` |
| `AG-PKG-010` | Brave Web Search Adapter | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `sources/web.py:WebSearchAdapter` (requires `WEB_SEARCH_API_KEY`) |
| `AG-PKG-011` | Conditional Vision Escalation (`OpenRouter` / `local_http`) | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `packaged/vision.py:should_escalate_to_vision`, `OpenRouterVisionProvider`, `LocalHttpVisionProvider` |
| `AG-PKG-012` | Authoritative `IdentityResolver` (4 States) | `FULLY_IMPLEMENTED` | `Unit test verified` | `packaged/identity.py:IdentityResolver` (`CONFIRMED`, `PROBABLE`, `AMBIGUOUS`, `UNIDENTIFIED`) |

## C. Restaurant Analysis & Dashboard (11)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-RST-001` | Public Restaurant Search & Haversine Nearby Ranking | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/public.py`, `core/geo.py`, `test_location.py` |
| `AG-RST-002` | Registered Branch Menu Matching (Name + Photo Cap) | `FULLY_IMPLEMENTED` | `Historical test result only` | `restaurant/pipeline.py:_match_dish` (`PHOTO_ONLY_CAP=0.6`), `test_restaurant_pipeline.py` |
| `AG-RST-003` | Immutable `RecipeVersion` & Scheduled `effective_from` | `FULLY_IMPLEMENTED` | `Historical test result only` | `restaurant/recipes.py`, `models/restaurant.py:RecipeVersion` |
| `AG-RST-004` | Separate Cross-Contact Records & Review Flag | `FULLY_IMPLEMENTED` | `Historical test result only` | `models/restaurant.py:CrossContactRecord`, `cross_contact_reviewed` |
| `AG-RST-005` | Unregistered Restaurant Fallback & Staff Questions | `FULLY_IMPLEMENTED` | `Mock tested only` | `restaurant/fallback.py:staff_questions`, `public_recipe_candidates` |
| `AG-RST-006` | Restaurant Dish Vision (`OpenRouter`) | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `restaurant/vision.py:identify_dish` (requires `OPENROUTER_API_KEY`) |
| `AG-RST-007` | Recipe AI Draft Assistant (`/menu/ai-assist`) | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `routes/restaurants.py:ai_assist_recipe` (OpenRouter + deterministic fallback) |
| `AG-RST-008` | Restaurant Dashboard (Overview, Branches, Menu, Team, Audit) | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/restaurants.py`, `pages/dashboard/*.tsx`, `test_dashboard.py` |
| `AG-RST-009` | Restaurant Unresolved Dish Review Queue | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/review.py:restaurant_list`, `pages/dashboard/Review.tsx` |
| `AG-RST-010` | Legacy Customer Feedback & Clarification Workflow | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/feedback.py`, `restaurant/feedback.py`, `test_feedback.py` |
| `AG-RST-011` | Staff Ingredient Allergen Pre-Check (`/ingredients/check`) | `FULLY_IMPLEMENTED` | `Static source inspection only` | `routes/restaurants.py:check_ingredients` |

## D. Shared Allergen Engine & AI/NLP (12)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-ENG-001` | Deterministic 4-Outcome Engine (`R1–R6`) | `FULLY_IMPLEMENTED` | `Runtime verified` | `engine/assess.py:assess`, `_decide`, `engine/rules.py`, `python -m app.evaluation` (52/52) |
| `AG-ENG-002` | Multi-Stage Text Cleaning & Compound Parsing | `FULLY_IMPLEMENTED` | `Runtime verified` | `engine/normalize.py:clean`, `parse_ingredients`, `test_normalization.py` |
| `AG-ENG-003` | Label-Only OCR Confusion Correction | `FULLY_IMPLEMENTED` | `Runtime verified` | `engine/normalize.py:ocr_correct`, `OCR_CONFUSIONS` |
| `AG-ENG-004` | Curated Spelling & Synonym/Exclusion Matching | `FULLY_IMPLEMENTED` | `Runtime verified` | `seed/spelling_data.py` (68 pairs), `seed/allergen_data.py` (15 allergens) |
| `AG-ENG-005` | RapidFuzz Fuzzy Matching (Cautious-Only Rule) | `FULLY_IMPLEMENTED` | `Runtime verified` | `engine/normalize.py:fuzzy_candidates` |
| `AG-ENG-006` | Hybrid Ingredient NER (Regex + Lexicon + Ontology) | `FULLY_IMPLEMENTED` | `Unit test verified` | `engine/ner.py:extract_entities`, `test_ai_ml_enhancements.py` |
| `AG-ENG-007` | Semantic Matching (`SentenceTransformer` + TF-IDF Fallback) | `FULLY_IMPLEMENTED` | `Unit test verified` | `engine/semantic.py:SemanticIndex`, `test_ai_ml_enhancements.py` |
| `AG-ENG-008` | Ontology & FoodOn Graph Traversal (`MAX_DEPTH=6`) | `FULLY_IMPLEMENTED` | `Runtime verified` | `engine/knowledge.py:KnowledgeBase`, `seed/concept_data.py` (209 concepts, 173 relations, 93 FoodOn IDs) |
| `AG-ENG-009` | Evidence Fusion, Freshness & Conflict Detection | `FULLY_IMPLEMENTED` | `Runtime verified` | `engine/assess.py:_prepare`, `_conflicts` |
| `AG-ENG-010` | Guarded Explanation (`template` + OpenRouter Rewrite) | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Unit test verified` | `engine/explain.py`, `core/llm.py:generate_explanation`, `test_openrouter_llm.py` |
| `AG-ENG-011` | OpenRouter OCR Ingredient Interpretation | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Mock tested only` | `core/llm.py:interpret_ocr_ingredients`, `packaged/pipeline.py`, `test_openrouter_llm.py` |
| `AG-ENG-012` | Manual Text Analysis Endpoint (`/api/analyze/text`) | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/analyze.py`, `sources/label.py`, `pages/customer/TextCheck.tsx` |

## E. Indian Food-Allergy Platform (9)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-IND-001` | Indian Ingredient Dictionary (28 items, en/mr/hi) | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/indian_platform.py`, `seed/indian_seed.py`, `pages/indian/ExploreIngredients.tsx` |
| `AG-IND-002` | Indian Regional Dish Explorer (31 dishes, en/mr/hi) | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/indian_platform.py`, `seed/indian_seed.py`, `pages/indian/ExploreDishes.tsx` |
| `AG-IND-003` | Hidden Ingredient Detector | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/indian_platform.py:hidden_detector`, `services/indian_platform.py` |
| `AG-IND-004` | Restaurant Question Assistant & Product Comparison | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/indian_platform.py`, `pages/indian/ToolsPages.tsx` |
| `AG-IND-005` | Learning Mode (10 Modules) & 15 Awareness Cards | `FULLY_IMPLEMENTED` | `Historical test result only` | `seed/learning_data.py`, `seed/indian_seed.py`, `pages/indian/LearningAndAwareness.tsx` |
| `AG-IND-006` | Personal Allergy Passport & Revocable Share Tokens | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/indian_platform.py`, `models/indian_platform.py`, `pages/indian/AllergyPassportPage.tsx` |
| `AG-IND-007` | Unicode Allergy Passport PDF (`en`, `mr`, `hi`) | `FULLY_IMPLEMENTED` | `Unit test verified` | `services/passport_pdf.py:build_passport_pdf`, `test_role_separation_workflows_pdf.py` (3/3) |
| `AG-IND-008` | India FSSAI Regulatory List Verification | `PARTIALLY_IMPLEMENTED` | `Static source inspection only` | `seed/regulatory_data.py` (`IN` list marked `status=unverified`) |
| `AG-IND-009` | Multilingual Frontend UI (`en`, `mr`, `hi`) | `FULLY_IMPLEMENTED` | `Runtime verified` | `frontend/src/i18n/` (`en.ts`, `mr.ts`, `hi.ts`), `npm run build` passed |

## F. Community Intelligence, Images & Realtime (7)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-COM-001` | Workflow A: 10-State Community Reports & Moderation | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/community.py`, `community/service.py`, `test_community_intelligence_e2e.py` |
| `AG-COM-002` | Workflow B: Community Knowledge Sharing & Reactions | `FULLY_IMPLEMENTED` | `Unit test verified` | `routes/community_sharing.py`, `models/community.py:CommunityContribution`, `test_role_separation_workflows_pdf.py` |
| `AG-COM-003` | Restaurant/Dish Follows & Notifications | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/community.py`, `components/NotificationBell.tsx` |
| `AG-COM-004` | Transactional `DomainEvent` + WebSocket `/api/ws` | `PARTIALLY_IMPLEMENTED` | `Historical test result only` | `realtime/manager.py:ConnectionManager` (single-worker in-memory) |
| `AG-COM-005` | Indian Platform Community Corrections | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/indian_platform.py`, `models/indian_platform.py:CommunityCorrection` |
| `AG-IMG-001` | Automatic Ingredient Image Discovery (Openverse/Wikimedia) | `IMPLEMENTED_BUT_CONFIGURATION_DEPENDENT` | `Historical test result only` | `images/discovery.py`, `images/providers.py`, `test_ingredient_image_discovery.py` |
| `AG-IMG-002` | Botanical SVG Fallback Stickers & Admin Image Upload | `FULLY_IMPLEMENTED` | `Static source inspection only` | `images/stickers.py`, `routes/ingredient_images.py` |

## G. Governance, Administration & History (7)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-ADM-001` | Four-Eyes Knowledge Proposals + Regression Gate | `FULLY_IMPLEMENTED` | `Historical test result only` | `knowledge/workflow.py`, `seed/kb_regression.py`, `test_knowledge.py` |
| `AG-ADM-002` | Reviewer Role & Recommendation Workflow (`/reviewer`) | `FULLY_IMPLEMENTED` | `Unit test verified` | `routes/reviewer.py`, `pages/reviewer/ReviewerDashboard.tsx`, `test_role_separation_workflows_pdf.py` |
| `AG-ADM-003` | Unresolved Ingredient Queue | `FULLY_IMPLEMENTED` | `Historical test result only` | `engine/service.py:record_unresolved`, `routes/knowledge.py` |
| `AG-ADM-004` | Admin Platform Metrics, Traces, Sources & Audit | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/admin.py`, `routes/review.py`, `pages/admin/AdminPages.tsx` |
| `AG-ADM-005` | Customer Assessment History & Outdated Detection | `FULLY_IMPLEMENTED` | `Historical test result only` | `routes/history.py:_outdated`, `pages/customer/History.tsx` |
| `AG-ADM-006` | Public Decision Matrix (`/api/knowledge/decision-matrix`) | `FULLY_IMPLEMENTED` | `Static source inspection only` | `routes/knowledge.py:45`, `engine/decision_matrix.py` |
| `AG-ADM-007` | Personal Data & Location Privacy Notice | `PARTIALLY_IMPLEMENTED` | `Static source inspection only` | `docs/LIMITATIONS.md:49` notes formal privacy notice still needed |

## H. Engineering, Evaluation & Deployment (8)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-INF-001` | Shared Multi-Worker State (Redis/PubSub) | `PARTIALLY_IMPLEMENTED` | `Static source inspection only` | Throttling, limits, caches, breakers & WS rooms are single-process only |
| `AG-INF-002` | Analysis Endpoint Rate Limiting | `PARTIALLY_IMPLEMENTED` | `Static source inspection only` | `SECURITY.md:101` leaves `/api/analyze/*` rate limiting to reverse proxy |
| `AG-INF-003` | Transactional Alembic Migrations (`0001`–`0008`) | `FULLY_IMPLEMENTED` | `Historical test result only` | `backend/migrations/versions/`, `db/migrate.py`, `test_migrations.py` |
| `AG-INF-004` | Docker Compose, Render & Vercel Configs | `FULLY_IMPLEMENTED` | `Static source inspection only` | `docker-compose.yml`, `render.yaml`, `frontend/vercel.json` |
| `AG-INF-005` | CI Pipeline + 52-Check Safety Release Gate | `FULLY_IMPLEMENTED` | `Runtime verified` | `.github/workflows/ci.yml`, `python -m app.evaluation` (`52/52` passed) |
| `AG-RES-001` | Real-World Label Photo OCR Evaluation (>=50 Photos) | `PARTIALLY_IMPLEMENTED` | `Not tested` | `evaluation/ocr_eval.py` ready; only 25 synthetic images tested (`docs/OCR_REAL_WORLD_EVALUATION.md`) |
| `AG-RES-002` | Independent Expert Review (`expert-review-sheet.csv`) | `PARTIALLY_IMPLEMENTED` | `Not tested` | 255 rows awaiting external reviewer verdicts (`docs/LIMITATIONS.md:20`) |
| `AG-RES-003` | Held-Out Frozen Benchmark & Ablation Suite | `FULLY_IMPLEMENTED` | `Runtime verified` | `evaluation/heldout/`, `test_heldout_frozen.py`, `docs/experiments/2026-10-31-final/` |

## K. Deprecated / Replaced Features (2)
| ID | Feature | Impl. Status | Verif. Status | Evidence |
|---|---|---|---|---|
| `AG-DEP-001` | Anthropic Claude Explanation Integration | `DEPRECATED_OR_REPLACED` | `Static source inspection only` | Replaced by Gemini then OpenRouter (`core/llm.py`) |
| `AG-DEP-002` | Google Gemini Developer API Integration | `DEPRECATED_OR_REPLACED` | `Static source inspection only` | Replaced by OpenRouter on `2026-12-02` (`OPENROUTER_IMPLEMENTATION_REPORT.md`) |
