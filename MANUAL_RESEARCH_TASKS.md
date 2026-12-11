# Manual Research Tasks Requiring Human Involvement

This document lists **only** the research and validation activities that cannot be legitimately completed by software automation (without fabricating photographs, expert judgments, human study participants, or private API credentials).

None of these items block engineering functionality; they are **research validation** activities required before claiming real-world clinical/user/field validation in academic reports or papers.

---

## 1. Collect & Human-Verify >= 50 Real-World Packaged-Food Label Photographs
- **Why automation cannot complete it:** Synthetic/generated images (such as the 25 generated labels in `ocr_eval.py` or the 8 `1200x896` fixtures in `test-dataset/food-products/`) cannot substitute for real physical packaging photographs under authentic lighting, curvature, glare, and print-size conditions. Ground-truth ingredient transcriptions must reflect the actual printed package rather than an unverified online database entry.
- **Exact steps:**
  1. Photograph >= 50 real packaged food products (including Indian snacks/dairy/spices, curved pouches/bottles, glossy foil glare, low-light aisles, small fonts, and `Contains:` / `May contain:` blocks) and place them in `data/ocr-real/`.
  2. Run `cd backend; python -m app.evaluation.ocr_eval ../data/ocr-real --init-manifest`.
  3. Transcribe the exact printed ingredient list into `reference`, list expected `allergens`, tag `conditions`, record `source_url`/`product_id`/`license` (if any), and set `is_real_photo: true`, `provisional_annotation: false`, `verified_by_human: true`.
  4. Validate and evaluate inside the Docker test runner (with Tesseract 5.5.0):
     ```powershell
     docker compose -f docker-compose.test.yml run --rm --no-deps test-runner `
       sh -c "python -m app.evaluation.ocr_eval /app/../data/ocr-real --validate && python -m app.evaluation.ocr_eval /app/../data/ocr-real --report /docs/ocr-evaluation-real.md"
     ```
- **Required files:** `data/ocr-real/README.md`, `backend/app/evaluation/ocr_eval.py`, `docs/OCR_REAL_WORLD_EVALUATION.md`.
- **Estimated time:** ~2–3 hours (photography + transcription + verification).
- **Blocking status:** Blocks **real-world OCR research claims** only (engineering pipeline is complete and verified).

---

## 2. Independent Domain Expert Review (255 Benchmark Rows)
- **Why automation cannot complete it:** Developer-authored allergen-ingredient mappings cannot serve as independent clinical or nutritional validation.
- **Exact steps:**
  1. Send [`docs/expert-review-sheet.csv`](docs/expert-review-sheet.csv) and [`docs/EXPERT_REVIEW_INSTRUCTIONS.md`](docs/EXPERT_REVIEW_INSTRUCTIONS.md) to a qualified allergist, clinical dietitian, or food-safety specialist.
  2. Ask the expert to fill `reviewer agrees (yes/no)` and `reviewer note` without altering the pre-populated developer columns.
  3. Import and summarize the returned CSV:
     ```powershell
     cd backend
     python -m app.evaluation.expert_review ..\docs\expert-review-sheet.csv --report ..\docs\expert-review-summary.md
     ```
  4. Adjudicate any flagged disagreements before publishing final benchmark metrics.
- **Required files:** `docs/expert-review-sheet.csv`, `docs/EXPERT_REVIEW_INSTRUCTIONS.md`, `backend/app/evaluation/expert_review.py`.
- **Estimated time:** ~1.5–2 hours of expert review time.
- **Blocking status:** Blocks **independent domain-validation claims** only.

---

## 3. Human Usability & Safety-Comprehension Study
- **Why automation cannot complete it:** Simulated users cannot measure whether real human participants accurately distinguish `NOT_LISTED_IN_VERIFIED_RECORDS` from "guaranteed safe", understand `UNKNOWN` uncertainty, or interpret restaurant cross-contact warnings.
- **Exact steps:**
  1. Provide [`docs/usability-study/PARTICIPANT_INFO_AND_CONSENT.md`](docs/usability-study/PARTICIPANT_INFO_AND_CONSENT.md) and [`docs/usability-study/USABILITY_SCENARIOS_AND_QUESTIONNAIRE.md`](docs/usability-study/USABILITY_SCENARIOS_AND_QUESTIONNAIRE.md) to study participants (target N >= 10–15).
  2. Record anonymous task completion, comprehension answers, and Likert ratings in [`docs/usability-study/RESPONSES_TEMPLATE.csv`](docs/usability-study/RESPONSES_TEMPLATE.csv).
  3. Run the analysis script:
     ```powershell
     python docs/usability-study/analyze_usability.py docs/usability-study/RESPONSES_TEMPLATE.csv
     ```
- **Required files:** `docs/usability-study/*`.
- **Estimated time:** ~15–20 minutes per participant.
- **Blocking status:** Blocks **human-factors / usability evaluation claims** only.

---

## 4. Optional Live External API Smoke Checks (OpenRouter & Brave Search)
- **Why automation cannot complete it:** `OPENROUTER_API_KEY` and `WEB_SEARCH_API_KEY` are not provisioned in the local environment.
- **Exact steps:**
  ```powershell
  $env:OPENROUTER_API_KEY="sk-or-v1-..."
  $env:WEB_SEARCH_PROVIDER="brave"
  $env:WEB_SEARCH_API_KEY="BSA..."
  cd backend
  python -c "from app.core.llm import llm_service; print(llm_service.is_available(), llm_service.interpret_ocr_ingredients('Sugar, Whey Powder, Soy Lecithin'))"
  ```
- **Blocking status:** Optional live smoke verification only; deterministic fallbacks and mocked test coverage are complete.
