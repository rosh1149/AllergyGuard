# Expert Review Instructions & Adjudication Guide

## 1. Purpose
AllergyGuard's benchmark datasets (`backend/app/evaluation/datasets/` and `heldout/`) were authored by the development team. Before claiming independent domain validation, a qualified allergy, clinical nutrition, or food-safety specialist must review the 255 ingredient-to-allergen and scenario mappings in [`docs/expert-review-sheet.csv`](expert-review-sheet.csv).

## 2. What to Send the Expert
Send **only** [`docs/expert-review-sheet.csv`](expert-review-sheet.csv) along with these instructions:
1. Do **not** modify columns `set`, `case`, `input or sources`, `context`, `allergen`, `label`, or `justification` (these are the system/developer baseline annotations).
2. For each row, enter **`yes`** or **`no`** in `reviewer agrees (yes/no)`.
3. Whenever you enter `no` (or want to flag nuance, regional variation, or uncertainty), explain why in `reviewer note`.
4. Return the completed CSV along with your qualification summary (e.g., Clinical Dietitian / Allergist / Food Safety Specialist, years of experience, jurisdiction).

## 3. Importing & Summarizing Completed Reviews
```powershell
cd backend
python -m app.evaluation.expert_review ..\docs\expert-review-sheet.csv --report ..\docs\expert-review-summary.md
```
- The script validates every verdict (`yes`/`no`), computes overall and per-set (`development` vs `held-out`) agreement rates, and lists every disagreement under **Disagreements for adjudication**.
- Do **not** pre-fill or alter expert verdicts on behalf of a human reviewer.
