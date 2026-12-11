# AllergyGuard Role Dashboard Analysis

## 1. Scope and evidence

This document describes the application's four authenticated role surfaces using the implemented source code in `frontend/src`, `backend/app`, database migrations, tests, and project knowledge-base material.

It distinguishes:

- **Implemented**: a real route/component and persistent or live backend behavior are present.
- **Partially implemented**: the UI or backend exists, but an integration defect, optional provider dependency, incomplete workflow, or route mismatch limits it.
- **Non-functional**: visible or documented UI has no corresponding working route behavior in the inspected source.

No application code was changed while producing this analysis.

The primary evidence sources are:

- Frontend routing and role guards: `frontend/src/App.tsx`
- Authentication state and API transport: `frontend/src/auth/AuthContext.tsx`, `frontend/src/api/client.ts`
- Backend role dependencies: `backend/app/api/deps.py`
- Database models and migrations: `backend/app/models`, `backend/migrations/versions`
- Analysis engine: `backend/app/engine`
- Packaged and restaurant pipelines: `backend/app/packaged`, `backend/app/restaurant`
- API route modules: `backend/app/api/routes`
- Customer, owner, admin, reviewer, and community tests: `backend/tests`

## 2. Shared platform infrastructure

### Authentication and session handling

- JWT bearer authentication is the shared mechanism.
- `/api/auth/login`, `/api/auth/register/customer`, and `/api/auth/register/restaurant` create role-bearing tokens.
- `/api/auth/me` resolves the current user.
- `/api/auth/logout` increments `token_version`, and `/api/auth/change-password` rotates it and reissues a token.
- Old tokens become invalid after logout or password change.
- The frontend stores the token in `localStorage` and attaches it as `Authorization: Bearer`.

Source: `backend/app/api/routes/auth.py`, `backend/app/core/security.py`, `frontend/src/auth/AuthContext.tsx`, `frontend/src/api/client.ts`.

### Shared role model

The global roles are:

- `customer`
- `restaurant`
- `reviewer`
- `admin`

The restaurant role additionally has membership roles:

- `owner`: all restaurant management, including team and settings
- `manager`: menu, recipe, feedback, and review operations
- `staff`: read-only dashboard access

Source: `backend/app/models/user.py`, `backend/app/models/restaurant.py`, `backend/app/api/deps.py`.

### Shared frontend shell

All authenticated roles receive a top bar, notification UI, language switcher, logout menu, responsive sidebar, and role-specific home routing:

- customer -> `/`
- restaurant -> `/dashboard`
- reviewer -> `/reviewer`
- admin -> `/admin`

Frontend route guards reject a wrong role and redirect to the user's role home. Shared route protection is also enforced again in backend dependencies.

Source: `frontend/src/App.tsx`.

### Shared notifications and community infrastructure

Community reports, contributions, follows, notifications, preferences, real-time domain events, and audit records are backend-shared models and services.

Shared database entities include:

- `CommunityReport`
- `RestaurantReportResponse`
- `ModerationDecision`
- `Notification`
- `NotificationPreference`
- `UserRestaurantFollow`
- `UserDishFollow`
- `DomainEvent`
- `CommunityContribution`
- `CommunityConfirmation`

Source: `backend/app/models/community.py`, `backend/app/community/service.py`, `backend/app/realtime/manager.py`.

### Shared allergen-analysis infrastructure

The engine loads a versioned knowledge graph containing allergens, ingredient concepts, aliases, relations, regulatory lists, and FoodOn mappings. Text normalization, concept resolution, allergen-path traversal, source fusion, and a deterministic safety decision matrix are shared by customer text, packaged, and restaurant analysis.

Core components include:

- `normalize.py`: aliases, spelling variants, OCR-style normalization, compounds and modifiers
- `ner.py`: entity extraction
- `semantic.py`: NumPy TF-IDF subword/word similarity fallback and optional SentenceTransformer mode
- `knowledge.py`: concept graph traversal and allergen paths
- `assess.py`: rule application and final outcome
- `decision_matrix.py`: source and rule policy
- `explain.py` and `core/llm.py`: template explanations with optional LLM-generated explanations

The resulting outcomes are `PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, or `NOT_LISTED_IN_VERIFIED_RECORDS`.

Source: `backend/app/engine`, `backend/app/core/llm.py`, `backend/app/core/similarity.py`.

---

## 3. Customer dashboard

### Purpose and responsibilities

The Customer dashboard is the safety-facing product portal. A customer manages allergen declarations, checks packaged foods and restaurant dishes, views stored analysis history, uses Indian-food learning and awareness tools, submits feedback, participates in community reporting, and exports or deletes personal data.

The customer is also the only role intended to perform the three personal analysis pathways.

### Pages and modules

#### Home

- Personalized greeting and active allergy-profile summary
- Packaged-food, restaurant, and text-check shortcuts
- Recent assessments
- Unified search across Indian ingredients, dishes, awareness entries, and learning modules
- Links to exploration, passport, hidden-detector, learning, awareness, and correction modules

Source: `frontend/src/pages/customer/Home.tsx`.

#### Packaged-food check

- Accepts 1-3 photos, barcode text, product name, or combinations
- Shows the active allergy profile
- Displays photo quality, identity confidence, OCR text, extracted declarations, and AI interpretation
- Supports choosing among likely barcode matches
- Can transfer extracted text into a manual re-check
- Clears and restarts analysis

Backend: `POST /api/analyze/packaged`.

Source: `frontend/src/pages/customer/PackagedCheck.tsx`, `backend/app/api/routes/packaged.py`.

#### Restaurant check

- Finds registered restaurants by text or geolocation
- Supports a radius of 5, 10, 25, or 50 km
- Finds branches and menu items
- Supports dish name, dish photo, or menu selection
- Supports unregistered restaurants and manual dish/ingredient/staff-note input
- Generates an English/Marathi/Hindi server communication card
- Shows uncertainty and candidate dishes
- Submits customer feedback to the restaurant

Backend: `POST /api/analyze/restaurant`, public restaurant and menu routes.

Source: `frontend/src/pages/customer/RestaurantCheck.tsx`, `backend/app/api/routes/restaurant_analysis.py`, `backend/app/api/routes/public.py`.

#### Text check

- Accepts typed ingredient text, optional “may contain” text, and product name
- Calls the customer-specific text-analysis route
- Uses the shared assessment engine and stores the result

Backend: `POST /api/analyze/text`.

Source: `frontend/src/pages/customer/TextCheck.tsx`.

#### Allergy profile

- Selects standard allergens and custom free-text allergies
- Persists and refreshes the active profile
- Provides personal-data export and password-confirmed account deletion

Backend: `GET/PUT /api/me/allergy-profile`, `GET /api/me/export`, `DELETE /api/me`.

Source: `frontend/src/pages/customer/Profile.tsx`, `backend/app/api/routes/profile.py`, `backend/app/api/routes/account.py`.

#### Assessment history

- Lists, searches, and filters assessments
- Shows assessment detail, evidence, and result
- Displays knowledge/profile/recipe/product staleness warnings
- Re-check navigation for packaged, restaurant, and text assessments
- Deletes individual assessments
- Calculates aggregate history insights

Backend: `/api/me/assessments` and `/api/indian/history-insights`.

Source: `frontend/src/pages/customer/History.tsx`, `backend/app/api/routes/history.py`, `backend/app/api/routes/indian_platform.py`.

#### Suggestions and feedback

- Lists restaurant feedback suggestions
- Shows status, decision notes, and restaurant impact
- Allows an answer when the restaurant requests clarification

Backend: `GET /api/me/feedback`, `POST /api/me/feedback/{id}/clarification`.

Source: `frontend/src/pages/customer/Profile.tsx`, `backend/app/api/routes/feedback.py`.

#### Community

Customer community features include:

- Restaurant/dish discovery
- Dish and restaurant insights
- Dish/restaurant follows
- Public experience reports
- My reports
- Community contribution submission
- Contribution search/matching
- Confirm, dispute, and outdated reactions
- Restaurant-feedback reporting

Backend: community, community-sharing, notification, and follow routes.

Source: `frontend/src/pages/community/CommunityIntelligence.tsx`, `frontend/src/pages/community/CommunityWorkflows.tsx`, `backend/app/api/routes/community.py`, `backend/app/api/routes/community_sharing.py`.

#### Indian-food and safety modules

- Ingredient browser and detail pages
- Regional dish browser and detail pages
- Hidden-allergen detector
- Restaurant questions assistant
- Product comparison and saved comparisons
- Learning modules and quiz progress
- Allergen awareness cards
- Community correction submission and status
- Allergy passport, PDF export, share-link creation, and revocable public sharing
- Food label guide

Backend: `/api/indian/*`, `/api/public/passport/*`.

Source: `frontend/src/pages/indian`, `backend/app/api/routes/indian_platform.py`, `backend/app/services/passport_pdf.py`.

#### Account and settings

- Password change and token invalidation
- In-app notification preferences
- Privacy notices
- Personal-data export
- Account deletion

Source: `frontend/src/pages/customer/AccountSettings.tsx`.

### Customer backend services and database interactions

Customer data is stored in:

- `User`
- `CustomerAllergy`
- `CustomerCustomAllergy`
- `Assessment`
- `ProductSnapshot`
- `FeedbackSuggestion`
- `LearningProgress`
- `AllergyPassport`
- `PassportShareToken`
- `CommunityCorrection`
- `CommunityReport`
- `CommunityContribution`
- follows, confirmations, notifications, and preferences

Customer profiles are used in `profile_for()` and every analysis call. Assessments record outcomes, sources, traces, knowledge version, and recipe/product links but intentionally omit photos and customer identity from package analysis traces.

### Customer AI, ML, NLP, and algorithms

- Barcode normalization and image barcode decoding
- SHA-256 image deduplication
- Tesseract OCR with merged observations
- Photo-quality checks
- Optional barcode/OCR vision escalation
- Identity resolver, evidence aggregation, ambiguity and mixed-product detection
- Open Food Facts product lookup and manufacturer-page evidence
- Ingredient normalization and OCR-error correction
- NER and concept/alias matching
- Semantic similarity with TF-IDF and optional SentenceTransformer
- Knowledge-graph traversal and allergen hierarchy
- Rule-based source fusion
- Optional OpenRouter LLM explanation and ingredient interpretation
- Deterministic fallbacks when AI providers are unavailable
- Restaurant name/dish similarity and ambiguity handling
- Public-recipe and staff-question fallback logic
- History staleness comparison

### Customer permissions and restrictions

- Only users with `customer` role can use customer analysis routes.
- Customers can read, delete, and re-check only their own assessments.
- Customers cannot modify restaurant recipes or knowledge records.
- Passport public links are unauthenticated but use opaque random tokens stored only by hash and may be revoked or expire.
- Public community pages contain intentionally public, consented content; private profile data is not returned.

### Dependencies and interactions

- Customer checks consume restaurant menu and recipe records created by the restaurant dashboard.
- Customer reports and feedback feed restaurant and administrator/community workflows.
- Community contributions feed knowledge reviewer and administrator workflows.
- Knowledge and policy changes can mark old assessments outdated.
- The administrator dashboard monitors customer checks without customer identity or allergy-profile detail.

### Technical complexity and implementation scope

**Complexity: high.** This is the application's largest role surface because it combines OCR, identity resolution, external sources, knowledge graph reasoning, restaurant search, personal data, community workflows, localization, and geolocation.

### Implementation status

**Implemented:**

- Authentication and profile management
- Text, packaged, and restaurant analysis
- Assessment persistence and history
- Staleness indicators
- Data export and deletion
- Public restaurant and menu lookup
- Indian ingredient/dish/learning/passport/correction modules
- Restaurant feedback clarification
- Real community discovery and report/contribution actions

**Partially implemented:**

- Community workflow frontend calls in `CommunityWorkflows.tsx` include `/api` prefixes while `api()` already adds `/api`; these calls resolve to `/api/api/...` and are likely non-functional without a proxy rewrite.
- Reviewer calls use the same `/api`-prefix pattern and are covered in the Reviewer section.
- AI, OCR, barcode, location, and external-source features depend on provider configuration and runtime services.
- Fallback sticker and deterministic image modes are intentional substitutes, not a complete photographic catalog.
- Public geo-ranking depends on stored branch coordinates.

**Non-functional or not present:**

- No customer route is a known placeholder merely named in UI; but community calls with the double-prefix defect should not be assumed to work.
- The visible UI does not provide direct staff-only or admin-only operations to customers.

---

## 4. Restaurant Owner dashboard

### Purpose and responsibilities

The Restaurant Owner dashboard manages a restaurant tenant: overview metrics, branches, menu items, versioned recipes, allergen declarations, cross-contact information, staff feedback, uncertain dish matches, team roles, restaurant settings, and an operational audit log.

The role label is global `restaurant`; within the restaurant, owner, manager, and staff determine permissions.

### Pages and modules

#### Overview

- Restaurant identity and membership role
- Menu-item count
- Unverified recipe count
- Pending customer feedback count
- Team-member count
- Branch list and active status
- Add-dish shortcut for editors

Backend: `GET /api/restaurants/{restaurant_id}`.

Source: `frontend/src/pages/dashboard/Overview.tsx`.

#### Menu

- Filter by branch and status
- Filter for unverified recipes
- Create dishes
- Edit dish status
- Create immutable recipe versions
- Add ingredients and allergen codes
- Record cross-contact level, kind, and status
- Schedule effective dates
- Mark a current recipe verified
- Archive dishes while preserving history
- Review version diffs and warnings

Backend: `/api/restaurants/{restaurant_id}/menu` and `/versions`.

Source: `frontend/src/pages/dashboard/Menu.tsx`, `RecipeEditor.tsx`, `backend/app/api/routes/restaurants.py`.

#### Customer feedback

- Tabs for unverified, clarification requested, confirmed, and rejected suggestions
- Confirm, reject, or ask a customer for clarification
- Review feedback history and resulting recipe impact
- Confirmed feedback can create a new recipe version for some suggestion types

Backend: `/api/restaurants/{restaurant_id}/feedback`.

Source: `frontend/src/pages/dashboard/Feedback.tsx`, `backend/app/restaurant/feedback.py`.

#### Uncertain matches

- Displays dish matches customers could not confirm
- Allows owners/managers to resolve or dismiss review items
- Resolution notes are persisted

Backend: shared restaurant review-queue routes.

Source: `frontend/src/pages/dashboard/Review.tsx`, `frontend/src/components/ReviewQueue.tsx`.

#### Branches

- List branches
- Add, activate, and deactivate branches
- Set, change, or remove latitude/longitude
- Owner-only branch operations

Backend: `/api/restaurants/{restaurant_id}/branches`.

Source: `frontend/src/pages/dashboard/Admin.tsx`.

#### Team

- List membership records
- Add existing restaurant users or create a new restaurant account
- Change membership role
- Remove members
- Owner-only operations
- Prevents demoting/removing the final owner

Backend: `/api/restaurants/{restaurant_id}/team`.

Source: `frontend/src/pages/dashboard/Admin.tsx`.

#### Settings

- Edit restaurant name, cuisine, and description
- Owner-only mutation

Backend: `PATCH /api/restaurants/{restaurant_id}`.

Source: `frontend/src/pages/dashboard/Admin.tsx`.

#### Restaurant audit log

- Shows restaurant-scoped changes and feedback decisions
- Available to owner/manager/editor UI; staff UI hides it

Backend: `/api/restaurants/{restaurant_id}/audit`.

### Restaurant community module

The sidebar and community page expose:

- Customer reports for the restaurant
- Report response, confirmation, correction proposal, and cross-contact clarification
- Dish-level declaration updates
- Report/dish analytics
- Community notifications

Backend: `/api/community/restaurant/*` routes.

Source: `frontend/src/pages/community/CommunityIntelligence.tsx`.

### Restaurant backend services and database interactions

Primary entities:

- `Restaurant`
- `RestaurantMembership`
- `Branch`
- `MenuItem`
- `RecipeVersion`
- `IngredientRecord`
- `AllergenRecord`
- `CrossContactRecord`
- `FeedbackSuggestion`
- `ReviewItem`
- `AuditRecord`
- community report entities

The tenant boundary is `RestaurantAccess`. Every restaurant route receives a membership and filters or checks by `restaurant_id`. Staff, manager, and owner permissions are enforced in the route dependencies:

- `ANY_MEMBER`
- `EDITORS`
- `OWNERS`

### Restaurant AI, ML, NLP, and algorithms

- Optional LLM/OpenRouter recipe drafting for pasted recipe text
- Deterministic ingredient normalization fallback
- Candidate allergen-code lookup from the knowledge graph
- Recipe allergen and cross-contact warning generation
- Dish-photo recognition and dish-name similarity
- Minimum-match, ambiguity-margin, and confidence-cap logic
- Review-queue queueing for low-confidence, ambiguous, or unmatched dishes
- Effective-dated recipe version selection
- Community report and declaration workflow state machines

The AI recipe-assist endpoint never automatically saves or verifies a recipe.

Source: `backend/app/api/routes/restaurants.py`, `backend/app/restaurant/pipeline.py`, `backend/app/core/llm.py`.

### Restaurant permissions and restrictions

- Staff: read-only tenant access.
- Manager: owner-like menu, recipe, feedback, review, and branch-view operations but no team or restaurant settings mutations.
- Owner: all tenant operations.
- A user without membership receives 404 for the tenant ID to avoid probing.
- Team and settings operations require owner membership.
- Menu updates require editor membership.
- The frontend hides most mutation controls for staff, but backend dependencies remain the authoritative restriction.

Source: `backend/app/api/deps.py`, `frontend/src/pages/dashboard/DashboardLayout.tsx`.

### Dependencies and interactions

- Publishes menu and recipe records consumed by customer restaurant checks.
- Receives customer feedback and uncertain-match reviews.
- Responds to community reports and proposes recipe corrections.
- Administrator approval is required for some community correction workflows.
- Knowledge reviewers may inspect proposed community corrections.
- Restaurant audit data is separate from the platform administrator audit log.

### Technical complexity and implementation scope

**Complexity: medium-high.** The main complexity is tenant isolation, immutable versioning, effective dates, verification semantics, role combinations, feedback state transitions, and community moderation.

### Implementation status

**Implemented:**

- Overview, menu, recipe versions, branch, team, settings, feedback, and restaurant audit pages
- Owner/manager/staff frontend and backend role distinctions
- Verification state and version history
- Effective-dated recipes
- Staff cross-contact review fields
- Customer feedback lifecycle
- Restaurant uncertain-match review queue
- Restaurant community report and analytics routes

**Partially implemented:**

- AI recipe assist depends on OpenRouter and uses a deterministic fallback.
- Community analytics and real-time views depend on the shared community service and WebSocket infrastructure.
- Branch geolocation is implemented but dependent on owners supplying coordinates.
- Restaurant community forms and routes are present, but integration may vary around deployment/build configuration.

**Non-functional:**

- No core owner page is a confirmed placeholder.
- Staff can see menu and feedback content but mutation controls are blocked in UI and backend.

---

## 5. Administrator dashboard

### Purpose and responsibilities

The Administrator dashboard operates the platform: monitoring, traces, source health, knowledge governance, unresolved ingredients, approved manufacturer evidence, Indian-platform corrections, community final approvals, user-role management, and platform audit logging.

An administrator is not intended to expose customer identities or allergy profiles in monitoring views.

### Pages and modules

#### Monitoring

- Configurable 24-hour, 7-day, or 30-day windows
- Assessment totals and pathway counts
- Outcome distributions
- Latency percentiles
- Stage failures
- Conflict, low-confidence, and unresolved percentages
- Decision-rule counts
- Cache, background-job, photo-job, CPU, memory, and thread statistics
- Open review/unresolved counts
- Knowledge base version

Source: `frontend/src/pages/admin/AdminPages.tsx`, `backend/app/api/routes/admin.py`.

#### Review queue

- Shows uncertain packaged products, unreadable/incomplete labels, and uncertain or unmatched dishes
- Supports resolve/dismiss actions

Source: `frontend/src/components/ReviewQueue.tsx`, `backend/app/api/routes/review.py`.

#### Knowledge base

- Version and entity counts
- Proposed knowledge changes
- Concepts and relations
- Regulatory lists
- Change history
- Create proposals
- Approve/reject pending proposals
- Four-eye rule prevents a proposal creator from approving their own change
- Published changes are regression-tested and graph-validated

Source: `frontend/src/pages/admin/KnowledgePage.tsx`, `backend/app/api/routes/knowledge.py`, `backend/app/knowledge/workflow.py`.

#### Unidentified ingredients

- Lists unresolved OCR/ingredient text
- Shows occurrences, source types, candidate matches, reasons, and timestamps
- Links resolved text to an existing concept or marks it as not an ingredient

The “Link” flow only works after a suitable concept exists or a proposal has created it.

Source: `frontend/src/pages/admin/AdminPages.tsx`.

#### Data sources

- Source adapter names and descriptions
- Call and failure counts
- Average latency
- Last status

Source: `frontend/src/pages/admin/AdminPages.tsx`, `backend/app/sources`.

#### Approved manufacturer sites

- Add manufacturer brands/domains and product URL templates
- Validate domain and template ownership
- Remove approvals
- Manufacturer evidence becomes a stronger source for packaged lookups

Source: `backend/app/api/routes/admin.py`.

#### Assessment traces

- Filter by kind, duration, failure, and time
- Sort recent or slowest
- View technical stage trace and source types
- Explicitly excludes customer, checked ingredients, and allergy-profile detail

Source: `backend/app/api/routes/admin.py`.

#### Administrator audit log

- Platform-level knowledge, review, unresolved, manufacturer, role, and community actions
- Restaurant-specific actions remain in restaurant audit logs

Source: `backend/app/services/admin_audit.py`, `backend/app/api/routes/admin.py`.

#### Indian platform administration

- View community corrections
- Approve/reject or request information
- Add Indian ingredient records

Source: `frontend/src/pages/admin/AdminPages.tsx`, `backend/app/api/routes/indian_platform.py`.

#### Community final approvals

- Review community reports and community findings
- Moderate status transitions
- Apply approved restaurant correction proposals to a recipe version
- View community audit records

Source: `frontend/src/pages/community/CommunityIntelligence.tsx`, `backend/app/api/routes/community.py`, `backend/app/api/routes/community_sharing.py`.

#### User-role management

Although not linked as a separate sidebar item in the current `AdminLayout`, backend routes support:

- Listing users
- Changing a user's global role
- Auditing role changes

Source: `backend/app/api/routes/reviewer.py` and `backend/app/models/user.py`.

### Administrator backend services and database interactions

Primary data:

- `Assessment`
- `Trace` fields and stage JSON stored on assessments
- `ReviewItem`
- `UnresolvedIngredient`
- `KnowledgeProposal`
- `KnowledgeChange`
- `KnowledgeVersion`
- `ManufacturerSite`
- `CommunityCorrection`
- `CommunityReport`
- `CommunityContribution`
- `ModerationDecision`
- `AuditRecord`
- `User`

### Administrator AI, ML, NLP, and algorithms

The dashboard itself does not perform a separate ML model loop. It governs and observes ML/NLP pipelines:

- Metrics derive percentiles and counters from stored traces
- Source and stage health are read from adapter/process counters
- Knowledge proposals are validated against graph rules and regression cases
- Review and unresolved queues reflect model confidence and text-recognition ambiguity
- Community and community-correction workflows combine state transitions with reviewer recommendations

### Administrator permissions and restrictions

- All listed administrator routes require `CurrentAdmin`.
- Reviewers are explicitly accepted only by reviewer-specific routes and reject admin-only user-role operations.
- Monitoring intentionally omits customer identity and sensitive result detail.
- Knowledge proposals require a second administrator for approval.
- Community review recommendations from reviewers are not final publication actions.

Source: `backend/app/api/deps.py`.

### Dependencies and interactions

- Monitors all customer analysis types
- Receives unresolved knowledge and review queues
- Approves knowledge proposed by administrators and reviewer recommendations
- Approves manufacturer evidence
- Approves or rejects restaurant community corrections
- Receives reviewer notifications
- Reads restaurant community reports but does not replace the restaurant's own management of menu records

### Technical complexity and implementation scope

**Complexity: high.** It contains operational observability, knowledge governance, evidence provenance, approval safety, community moderation, and privacy-preserving diagnostics.

### Implementation status

**Implemented:**

- Monitoring, review queue, knowledge, unresolved items, sources, manufacturer, traces, audit, Indian corrections, and community final approvals
- Real metrics and trace data
- Graph and regression validation for knowledge approvals
- Admin-only user role backend routes
- No-customer-detail assessment trace API

**Partially implemented:**

- User-role management exists in backend but is not visibly linked in the current admin sidebar.
- Source, cache, and process metrics depend on runtime configuration and server state.
- Community final approval integration depends on the community workflow service and deployment state.

**Non-functional:**

- No separate placeholder admin page was found in routing.
- Any page without backend data will render a loading or empty state rather than fabricated records.

---

## 6. Knowledge Reviewer dashboard

### Purpose and responsibilities

The Knowledge Reviewer is a verification role that inspects technical evidence and recommends decisions. It does not publish global knowledge, make final administrator approvals, or manage users.

### Pages and modules

The dashboard is one main workspace with:

- Pending/completed/all status filters
- Proposed knowledge changes
- Community restaurant reports and proposed correction snapshots
- Community shared findings
- Recommend approve, recommend reject, needs evidence, or return for correction actions
- Technical verification notes

Source: `frontend/src/pages/reviewer/ReviewerDashboard.tsx`.

### Backend services and database interactions

`GET /reviewer/tasks` combines:

- `KnowledgeProposal`
- `CommunityReport`
- `CommunityContribution`
- open `ReviewItem`

It returns the first 20 open uncertain matches as supplemental task context.

Recommendation endpoints:

- `POST /reviewer/proposals/{proposal_id}/recommend`
- `POST /reviewer/reports/{report_id}/recommend`
- `POST /reviewer/contributions/{contribution_id}/recommend`

Each endpoint:

- Requires reviewer or administrator role
- Stores recommendation and notes
- Sets the source entity to reviewer/expert-reviewed state
- Writes audit data
- Sends notifications to administrators
- Does not itself publish or approve the change

Admin-only user routes in the same module remain protected separately.

Source: `backend/app/api/routes/reviewer.py`.

### Knowledge Reviewer AI, ML, NLP, and algorithms

The reviewer does not run a model or algorithm directly. The reviewer inspects:

- Proposal payload and source evidence
- Community correction ingredient/allergen snapshots
- Confirmation/dispute counts
- Uncertain-match summaries and occurrences
- The associated technical state maintained by the analysis engine

The decision is human and recommendation-only.

### Permissions and restrictions

- `require_reviewer` allows both `reviewer` and `admin`.
- A reviewer cannot recommend on their own knowledge proposal.
- Final proposal, report, and contribution decisions remain with administrators.
- User-role endpoints require `CurrentAdmin`, so reviewers receive 403.
- Recommendation records are atomic and reject stale or already-finalized work with 409/400 responses.

### Dependencies and interactions

- Knowledge changes originate in administrator proposals or unresolved-knowledge workflow.
- Community reports originate with customers and are visible to restaurants.
- Community contributions originate with customers.
- Reviewer recommendations notify every administrator account.
- Administrators perform the final community or knowledge decision.

### Technical complexity and implementation scope

**Complexity: medium.** The core implementation is a review queue and recommendation workflow with concurrency and role separation, while the evidence itself comes from several other dashboards and engine systems.

### Implementation status

**Implemented:**

- Task aggregation
- Status filters
- Recommendation submission
- Reviewer notes
- Concurrency safeguards
- Audit and administrator notifications
- Reviewer/admin role distinctions

**Partially or not functional:**

- `ReviewerDashboard.tsx` calls `api("/api/reviewer/...")`. Because `api()` prepends `/api`, the browser requests `/api/api/reviewer/...`, while backend routes are `/api/reviewer/...`. The current source therefore presents a likely broken reviewer load and submit integration.
- The UI does not provide direct evidence-document viewing or external-source verification; it displays payload, source text, proposed snapshots, counts, and notes rather than a dedicated evidence inspection panel.
- The backend includes open uncertain matches, but the reviewer UI currently does not render `tasks.uncertain_matches`.

---

## 7. Role-specific versus shared functionality

| Area | Customer | Restaurant Owner/Membership | Administrator | Knowledge Reviewer |
|---|---|---|---|---|
| Authentication/profile | Yes | Yes | Yes | Yes |
| Allergy analysis | Core role | Not primary; participates through menu records | Monitoring only | Evidence context only |
| Menu/recipes | Reads public results | Core role | Community final decision only | No direct menu editing |
| Feedback to restaurant | Submits/responds | Reviews/confirms | Oversees community workflow | Recommends on reports |
| Knowledge graph | Uses in analysis | Recipe allergen assistance | Final governance | Technical recommendation |
| Community reports | Submits/views | Responds/proposes | Final moderation | Expert recommendation |
| Community contributions | Submits/confirms | Not main role | Final approval | Expert recommendation |
| Monitoring/traces | No | Tenant audit | Platform monitoring | No |
| Team/branch management | No | Owner/manager scope | No direct team route | No |
| User-role management | No | No | Yes | No |

---

## 8. Shared database model inventory

The complete role architecture depends on these model groups:

- Identity and profiles: `users`, `customer_allergies`, `customer_custom_allergies`, `restaurant_memberships`
- Restaurants: `restaurants`, `branches`, `menu_items`, `recipe_versions`, `ingredient_records`, `allergen_records`, `cross_contact_records`
- Assessments: `assessments`, `product_snapshots`
- Knowledge: `ingredient_concepts`, `concept_aliases`, `concept_relations`, `allergen_hierarchy`, `regulatory_lists`, `knowledge_proposals`, `knowledge_changes`, `knowledge_versions`, `unresolved_ingredients`
- Review: `review_items`
- Community: reports, responses, moderation decisions, notifications, follows, contributions, confirmations, domain events
- Indian platform: ingredients, dishes, comparisons, learning progress, passports, share tokens, corrections, awareness cards
- Audit: platform/restaurant audit records

---

## 9. Known source-based implementation gaps

1. **Reviewer API double-prefix mismatch**: `api()` prepends `/api`, but reviewer UI paths start with `/api`.
2. **Community workflow API double-prefix mismatch**: report and contribution calls in `CommunityWorkflows.tsx` start with `/api`.
3. **Optional external providers**: OCR/vision/barcode/network features are implemented but require runtime packages, services, credentials, or network access.
4. **AI providers are fallback-oriented**: LLM explanations and recipe assistance have deterministic fallbacks.
5. **Restaurant user-role management**: membership roles are fully implemented in backend and UI; global customer accounts may not convert to restaurant accounts unless team creation rules allow it.
6. **Admin user-role UI**: role management exists in backend but is not exposed in the current admin page navigation.
7. **Community real-time infrastructure**: WebSocket/domain-event models exist, and UI subscribes to rooms, but external deployment and runtime connection still determine the live behavior.
8. **Photo storage**: assessment history does not store photos; packaged processing is in-memory.
9. **Visible UI is not proof**: route-level APIs and database writes were used as the basis for status classification, not visual presence alone.

