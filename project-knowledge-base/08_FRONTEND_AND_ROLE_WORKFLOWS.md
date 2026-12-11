# 08 — Frontend and Role Workflows

## 1. Frontend Architecture (`frontend/src/`)
- **Stack:** React `19.3.1`, TypeScript `5.9.3`, React Router `7.18.5`, Vite `7.3.7`.
- **Entry & Shell:** `main.tsx` -> `App.tsx` (`AuthProvider`, `I18nProvider`, `SyncProvider` inside `RequireRole`).
- **API Client (`api/client.ts`):** Reads JWT from `localStorage` (`allergyguard.token`), prepends `VITE_API_BASE_URL` + `/api`, dispatches `allergyguard:logout` on HTTP `401`.
- **Realtime (`api/sync.tsx`):** Connects WebSocket to `/api/ws?token=...`, manages unread notifications, room subscriptions, and event deduplication.
- **Multilingual UI (`i18n/`):** `en.ts`, `mr.ts` (Marathi), `hi.ts` (Hindi), plus `locField()` helper for multilingual backend objects.

## 2. Role-Based Route Map (`frontend/src/App.tsx`)

### Guest Routes (`<GuestOnly />` + Public)
- `/login` (`LoginPage`), `/signup` (`SignupPage`), `/signup/restaurant` (`RestaurantSignupPage`)
- `/passport/shared/:token` (`SharedPassportViewPage` — public revocable passport view)

### Customer Routes (`<RequireRole role="customer" />` — 23 routes)
- Core Checks: `/` (`HomePage`), `/check/packaged` (`PackagedCheckPage`), `/check/restaurant` (`RestaurantCheckPage`), `/check/text` (`TextCheckPage`)
- Profile & History: `/profile` (`ProfilePage`), `/history` (`HistoryPage`), `/history/:id` (`HistoryDetailPage`), `/feedback` (`MyFeedbackPage`), `/guide` (`FoodLabelGuidePage`)
- Community: `/community` (`CustomerCommunityPage`), `/community/restaurant-feedback` (`RestaurantFeedbackPage`), `/community/reports/:reportId` (`ReportDetailPage`), `/community/share` (`CommunitySharePage`), `/community/share/:contributionId` (`ContributionDetailPage`)
- Indian Platform & Tools: `/explore/ingredients` (`ExploreIngredientsPage`), `/explore/ingredients/:slug` (`IngredientDetailPage`), `/explore/dishes` (`ExploreDishesPage`), `/explore/dishes/:slug` (`DishDetailPage`), `/tools/hidden-detector` (`HiddenDetectorPage`), `/tools/questions` (`RestaurantQuestionsPage`), `/tools/compare` (`CompareProductsPage`), `/learn` (`LearningModePage`), `/awareness` (`AwarenessCardsPage`), `/corrections` (`CorrectionsPage`), `/passport` (`AllergyPassportPage`)

### Restaurant Routes (`<RequireRole role="restaurant" />` — 11 nested routes under `/dashboard`)
- `/dashboard` (`OverviewPage`), `/dashboard/menu` (`MenuPage`), `/dashboard/menu/new` (`NewMenuItemPage`), `/dashboard/menu/:itemId` (`MenuItemPage` + `RecipeEditor.tsx`), `/dashboard/feedback` (`FeedbackPage`), `/dashboard/review` (`ReviewPage`), `/dashboard/branches` (`BranchesPage`), `/dashboard/team` (`TeamPage`), `/dashboard/settings` (`SettingsPage`), `/dashboard/audit` (`AuditPage`), `/dashboard/community` (`RestaurantCommunityPage`)

### Reviewer Routes (`<RequireRole role="reviewer" />` — 1 route)
- `/reviewer` (`ReviewerDashboardPage` — tabs for proposals, community reports, community findings, uncertain matches)

### Admin Routes (`<RequireRole role="admin" />` — 10 nested routes under `/admin`)
- `/admin` (`MonitoringPage`), `/admin/review` (`AdminReviewPage`), `/admin/knowledge` (`KnowledgePage`), `/admin/unresolved` (`UnresolvedPage`), `/admin/sources` (`SourcesPage`), `/admin/manufacturers` (`ManufacturerSitesPage`), `/admin/traces` (`TracesPage`), `/admin/audit` (`AdminAuditPage`), `/admin/indian` (`IndianAdminPage`), `/admin/community` (`AdminCommunityPage`)

## 3. Notable Frontend UX & Safety Features
- **Short Answer First (`ResultView.tsx`):** Displays an at-a-glance outcome summary per user allergen before detailed evidence chains, FoodOn IDs, and conflicts.
- **Upload Guardrails (`PhotoPicker.tsx` / `PackagedCheck.tsx`):** Prevents duplicate file selection, generates `Idempotency-Key` headers, shows per-photo quality notes, `targeted_requests`, and `alert_level`.
- **Accessibility & Responsive Design:** Skip link (`#main-content`), collapsible desktop sidebar + mobile drawer (`app-sidebar`), keyboard `Escape` handling, and ARIA attributes.
- **Demo Environment Banner (`TopBar`):** Polls `GET /api/health` and displays `DEMO ENVIRONMENT · Sample data` when `demo_mode` is true.
