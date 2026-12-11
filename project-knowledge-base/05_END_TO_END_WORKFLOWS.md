# 05 — End-to-End Workflows

Every major workflow is traced from the React frontend (`frontend/src/`) through FastAPI routes (`backend/app/api/routes/`), domain services/pipelines, and database persistence.

## 1. Packaged-Food Analysis Sequence (Photos / Barcode / Product Name)

```mermaid
sequenceDiagram
  actor C as Customer
  participant UI as PackagedCheckPage
  participant API as POST /api/analyze/packaged
  participant ORCH as orchestrate_packaged_processing
  participant BC as zxingcpp + OFFAdapter
  participant OCR as Tesseract OCR
  participant VIS as VisionProvider (OpenRouter/Local)
  participant ID as IdentityResolver
  participant ENG as Engine assess() + explain()
  participant DB as PostgreSQL

  C->>UI: Upload 1-3 photos / barcode / product name
  UI->>API: FormData + Idempotency-Key + JWT
  API->>API: Check _IDEMPOTENCY_CACHE + load_uploads (<=3, <=10MB, <=60MP)
  API->>ORCH: Launch async orchestration
  ORCH->>ORCH: SHA-256 deduplicate_loaded_images()
  par Barcode & OCR in ThreadPoolExecutor
    ORCH->>BC: scan_image_barcodes() (0°, 90°, 270°)
    ORCH->>OCR: run_ocr_with_provenance()
  end
  BC-->>ORCH: Physical barcodes (GTIN validated)
  ORCH->>BC: Progressive OpenFoodFactsAdapter.lookup() (cache + circuit breaker)
  BC-->>ORCH: OffProduct (or saved ProductSnapshot fallback)
  alt should_escalate_to_vision() is True
    ORCH->>VIS: identify_product() (advisory only)
    VIS-->>ORCH: ProductGuess
  end
  OCR-->>ORCH: MergedOcrEvidence (ingredients, Contains, May contain)
  ORCH->>ID: IdentityResolver.resolve() -> CONFIRMED|PROBABLE|AMBIGUOUS|UNIDENTIFIED
  API->>ENG: EvidenceAggregator -> analyze_for_user()
  ENG->>ENG: normalize -> NER -> KB graph -> fuse -> R1-R6 -> guarded explain()
  ENG->>DB: store_assessment() (no photos) + bg record_unresolved() + queue_flags_later()
  API-->>UI: PackagedAnalysisOut
```

### Key Workflow Details (Packaged, Text, Restaurant)
1. **Customer Registration & Allergy Profile (`SignupPage` -> `POST /api/auth/register/customer` -> `ProfilePage` -> `PUT /api/me/allergy-profile`)**:
   - Sign-up requires `allergy_profile` (`allergen_codes` and/or `custom_allergies`). Stored in `customer_allergies` and `customer_custom_allergies`. Updates also enqueue ingredient image discovery (`enqueue_discovery`) for custom terms.
2. **Packaged-Food Analysis (`PackagedCheckPage` -> `POST /api/analyze/packaged`)**:
   - Supports barcode, 1–3 photos, and/or product name. `Idempotency-Key` cached 300s.
   - `IdentityResolver` (`backend/app/packaged/identity.py`) enforces that **only `CONFIRMED` identity** authorizes product-specific DB evidence. AI vision barcode digits are never treated as physical barcodes.
3. **Manual Ingredient Text Analysis (`TextCheckPage` -> `POST /api/analyze/text`)**:
   - `LabelTextAdapter.convert()` creates a `label_text` `EvidenceSource` (`confidence=1.0`, `complete=True`), runs `analyze_for_user()`, stores `Assessment(kind="text")`.
4. **Registered Restaurant Dish Analysis (`RestaurantCheckPage` -> `POST /api/analyze/restaurant`)**:
   - Customer searches via `GET /api/public/restaurants` or `POST /api/public/restaurants/search` (Haversine ranking; customer coords never stored/logged).
   - `run_restaurant_pipeline()` (`backend/app/restaurant/pipeline.py`) matches `menu_item_id`, `dish_name` (`name_similarity`), or dish photo (`restaurant/vision.py`, capped at `PHOTO_ONLY_CAP = 0.6`).
   - Selects latest `RecipeVersion` with `effective_from <= now`. `verified` + fresh (`<= 365d`) supports absence (`restaurant_verified`); `unverified` (`restaurant_unverified`) only shows presence. Cross-contact records are attached separately.
5. **Unregistered Restaurant Dish Analysis (`RestaurantCheckPage` -> `POST /api/analyze/restaurant` with `restaurant_name`)**:
   - No `restaurant_id`. Optionally queries `public_recipe_candidates()` (`OpenRouterService.discover_public_recipe()` + Brave Search if configured). Passed as `public_recipe` (`UNKNOWN` at best). Always returns deterministic + optional AI `staff_questions()`.
6. **Restaurant Recipe Creation & Verification (`MenuPage` / `NewMenuItemPage` / `MenuItemPage` -> `POST /api/restaurants/{id}/menu`, `POST .../versions`, `POST .../verify`)**:
   - `EDITORS` (`owner`, `manager`) create immutable `RecipeVersion` snapshots. Optional `POST /api/restaurants/{id}/menu/ai-assist` drafts candidate ingredients via OpenRouter (or deterministic fallback) without auto-saving or verifying.
7. **Restaurant Feedback & Community Reports (2 Parallel Systems)**:
   - **Legacy/Direct Feedback (`FeedbackForm` / `MyFeedbackPage` -> `POST /api/feedback` -> `POST /api/restaurants/{id}/feedback/{id}/decision`)**: Staff can confirm (creates verified `RecipeVersion`), reject, or request clarification (`POST /api/me/feedback/{id}/clarification`).
   - **Community Intelligence Workflow A (`RestaurantFeedbackPage` -> `POST /api/community/reports`)**: 10-state lifecycle (`SUBMITTED` -> `UNDER_REVIEW` / `RESTAURANT_RESPONDED` / `CORRECTION_PROPOSED` -> `EXPERT_REVIEWED` -> `APPROVED` / `REJECTED` / `RESOLVED`), duplicate `submission_hash` guard, restaurant response (`POST /api/community/restaurant/reports/{id}/respond`), reviewer recommendation (`POST /api/reviewer/reports/{id}/recommend`), and admin moderation (`POST /api/community/admin/reports/{id}/moderate`).
8. **Community Knowledge Sharing — Workflow B (`CommunitySharePage` -> `POST /api/community/contributions`)**:
   - Customer shares packaged/restaurant/text/ingredient findings (`CommunityContribution`), others react (`confirm`/`dispute`/`outdated` via `POST .../react`), reviewers recommend (`POST /api/reviewer/contributions/{id}/recommend`), admins moderate (`POST /api/community/admin/contributions/{id}/moderate`). Never automatically becomes authoritative engine truth.
9. **Knowledge Proposal & Four-Eyes Approval (`KnowledgePage` -> `POST /api/knowledge/proposals` -> `POST /api/reviewer/proposals/{id}/recommend` -> `POST /api/knowledge/proposals/{id}/decision`)**:
   - Admin proposes concept/alias/relation/FoodOn mapping/regulatory entry. Reviewer (cannot be proposer) recommends. Second admin approves -> `workflow.decide()` runs `validate_kb()` + `kb_regression.py` + safety benchmark; if any fail, proposal is rejected and **not** published. Passing creates a new `KnowledgeVersion` and `KnowledgeChange`.
10. **Allergy Passport & Unicode PDF (`AllergyPassportPage` -> `GET/PUT /api/indian/passport`, `GET /api/indian/passport/pdf`, `POST /api/indian/passport/share`, `GET /api/public/passport/{raw_token}`)**:
    - Generates A4 PDF in `en`, `mr`, or `hi` using `fpdf2` (`services/passport_pdf.py`) with system Unicode/Devanagari fonts (`Nirmala.ttf`, `NotoSansDevanagari`, `Lohit-Devanagari`, `DejaVuSans`). Share tokens are SHA-256 hashed (`PassportShareToken`), revocable, and time-limited.
11. **Ingredient Image Discovery (`IngredientImage.tsx` -> `GET /api/ingredient-images/lookup`, `POST /api/ingredient-images/batch`)**:
    - Checks `ingredient_images` DB cache -> enqueues background discovery (`OpenverseProvider`, `WikimediaProvider`) -> validates license & relevance score (`>= 45.0`), re-encodes to WebP in `storage/ingredient_images/` -> falls back to deterministic botanical SVG sticker (`/api/ingredient-images/fallback/{category}`).
12. **Assessment History & Outdated Detection (`HistoryPage` -> `GET /api/me/assessments`)**:
    - `_outdated()` checks if `knowledge_version`, `recipe_version_id`, or `product_snapshot_id` has been superseded since the assessment was saved.
13. **Real-Time Notifications (`SyncProvider` -> `WS /api/ws?token=...` + `GET /api/community/notifications`)**:
    - Transactional `DomainEvent` records are committed in PostgreSQL and broadcast via `ConnectionManager.broadcast_event()` to authorized rooms (`user:{id}`, `restaurant:{id}`, `role:admin`, `public:*`).
14. **Administrative Monitoring (`MonitoringPage`, `TracesPage`, `SourcesPage`, `AdminAuditPage`)**:
    - Aggregates `Assessment.trace` latencies, rule counts, `adapter_health()`, `background_stats()`, `image_job_stats()`, `process_stats()`, and `AuditRecord` logs without exposing PII or allergy profiles.
