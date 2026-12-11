# AllergyGuard Privacy Policy Draft

> **Disclaimer:** This is a technical privacy-policy draft grounded in AllergyGuard's current source code (`2026-12-11`). It is **not** legal advice and has not undergone formal legal compliance review.

## 1. Data We Collect and Store
- **Account & Allergy Profile:** Email address, full name, bcrypt-hashed password, role, `token_version` (for session revocation), selected standard allergens, and custom allergens (`users`, `customer_allergies`, `customer_custom_allergies`).
- **Assessment History:** Textual analysis results, evidence source summaries, timestamps, and product snapshot references (`assessments`). **Uploaded food and dish photos are processed in memory and never stored in the database or on disk.**
- **Community & Feedback:** Reports submitted via `/api/community/reports` or `/api/feedback` (`community_reports`, `community_contributions`, `feedback_suggestions`). Private assessments are never published automatically; community sharing requires an explicit user submission.
- **Allergy Passport:** When you generate or share an Allergy Passport link (`/api/indian/passport`), only the selected passport fields are exposed via the share token.

## 2. External Processing Disclosures
- **Open Food Facts (`world.openfoodfacts.org`):** Barcodes and product-name queries are sent to look up public product ingredient records.
- **OpenRouter API (when `OPENROUTER_API_KEY` is configured):** If OCR is unclear/incomplete, vision escalation is triggered, or LLM explanation/question enhancement is enabled, label text or uploaded photos (and optional allergy context for explanations) may be transmitted to OpenRouter. **Your email, name, and password are never sent.**
- **Brave Web Search (when `WEB_SEARCH_API_KEY` is configured):** Product brand/name queries may be sent to locate public manufacturer or recipe pages.
- **Location:** Browser geolocation or typed city/location is used only on demand to rank nearby registered restaurants (`/api/public/restaurants/nearby`) and is not tracked in the background.

## 3. Your Data Controls
- **Export:** Download a complete JSON export of your account, allergy profile, saved assessments, and feedback via `GET /api/me/export` (Profile page -> *Download my data*).
- **Session Revocation:** Clicking *Log out* calls `POST /api/auth/logout`, bumping `token_version` on the server to immediately invalidate all active JWTs. Changing your password (`POST /api/auth/change-password`) also revokes all prior tokens.
- **Account Deletion:** `DELETE /api/me` permanently deletes your account, allergy profile, and saved assessment history. Previously submitted restaurant suggestions are retained without your identity for restaurant food-safety auditability.
