# Manual Actions Required

All automated software engineering, database migrations, backend/frontend integrations, Docker builds, and automated E2E/unit/integration tests are complete. The remaining items require genuine human action, external credentials, or human domain research:

1. **Optional Free OpenRouter API Key (`OPENROUTER_API_KEY`):**
   - Core assessments (Packaged, Restaurant, Text, Explore, Passport) work completely offline/locally at ₹0 with `OPENROUTER_API_KEY` unset.
   - To enable optional free-tier OpenRouter vision/text escalation (`openrouter/free`, strict zero-cost policy, 45 req/day cap), add a free-tier `OPENROUTER_API_KEY=...` to `.env` and restart the `backend` container.
2. **Independent Expert Knowledge Review:**
   - Complete human allergy/nutrition expert verdicts in [expert-review-sheet.csv](file:///c:/sem5/edi/AllergyGuard/docs/expert-review-sheet.csv) following [EXPERT_REVIEW_INSTRUCTIONS.md](file:///c:/sem5/edi/AllergyGuard/docs/EXPERT_REVIEW_INSTRUCTIONS.md).
3. **Real-World Package Photograph Collection & Usability Study:**
   - Collect and human-verify additional real-world packaged-food photographs beyond existing fixtures, and execute participant comprehension sessions using `docs/usability-study/`.
