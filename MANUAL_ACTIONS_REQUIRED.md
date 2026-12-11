# Manual Actions Required

This list contains **only** the activities that genuinely require human action, external paid/private credentials, or human study participants. All feasible software engineering, database migrations, automated tests, and documentation tasks have been completed.

---

## 1. Optional Live External API Smoke Tests (When Provisioning Credentials)
- **OpenRouter Free API (`OPENROUTER_API_KEY`, $0 account — no card required):**
  ```powershell
  $env:OPENROUTER_API_KEY="sk-or-v1-..."
  cd backend
  python -c "from app.core.llm import llm_service; print(llm_service.is_available(), llm_service.interpret_ocr_ingredients('Sugar, Whey Powder, Soy Lecithin'))"
  ```
- **Production Secrets:** Before deploying to Render/production, set a strong random `JWT_SECRET` (`openssl rand -hex 32`), set `ENVIRONMENT=production`, `SEED_DEMO_DATA=false`, `CORS_ORIGINS`, `TRUSTED_PROXY_IPS`, and optionally `REDIS_URL` (`docker compose --profile redis up -d`).

## 2. Optional Playwright Browser E2E Walkthrough
- Playwright (`playwright` npm package + Chromium) is not installed on this Windows host. To run the headless browser walkthrough against the running Docker stack (`http://localhost:8080`):
  ```powershell
  cd frontend
  npm install --no-save playwright
  npx playwright install chromium
  node e2e/walkthrough.cjs
  ```

## 3. Human Research Validation Activities (See `MANUAL_RESEARCH_TASKS.md`)
1. **Real-World OCR Dataset (>= 50 photos):** Collect & human-transcribe >= 50 real packaged-food label photos into `data/ocr-real/`, then run `ocr_eval.py --validate` and `ocr_eval.py` inside `test-runner`.
2. **Independent Expert Review:** Send `docs/expert-review-sheet.csv` (255 rows) + `docs/EXPERT_REVIEW_INSTRUCTIONS.md` to a qualified allergist/dietitian/food-safety specialist and import verdicts with `python -m app.evaluation.expert_review`.
3. **Human Usability & Comprehension Study:** Conduct sessions using `docs/usability-study/` and analyze `RESPONSES_TEMPLATE.csv` with `analyze_usability.py`.
