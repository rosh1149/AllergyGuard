# Independent Expert Review Workflow

> **Status: External validation pending.**
> `docs/expert-review-sheet.csv` contains 255 benchmark cases annotated by the original developer. Independent expert review has **not** yet been completed.

## 1. Preserving Original Annotations

Do **not** overwrite the original `label` or `justification` columns in `docs/expert-review-sheet.csv`.
When an independent reviewer (e.g., a registered dietitian or food-safety specialist) conducts the review:

1. Copy `docs/expert-review-sheet.csv` to a separate reviewer file (for example `docs/expert-review-reviewer1.csv`).
2. Fill in only:
   - `reviewer agrees (yes/no)`: `yes` or `no`
   - `reviewer note`: required whenever `no`, explaining the discrepancy or proposed label.
3. Keep the original developer `label` column untouched so agreement statistics remain auditable.

## 2. Computing Agreement & Adjudicating Disagreements

Run the review summary tool inside the backend environment:

```bash
python -m app.evaluation.expert_review docs/expert-review-reviewer1.csv --report docs/expert-review-summary.md
```

- Rows with blank `reviewer agrees (yes/no)` are counted as **pending** (never as agreed).
- Every `no` row is listed under **Disagreements for adjudication** with its `case` ID, developer `label`, and `reviewer note`.
- Disagreements must be resolved by consensus or a second reviewer before updating any benchmark dataset, with changes recorded in `docs/DATASETS.md`.
