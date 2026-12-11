# Real-World OCR Evaluation Guide

> **Status: External validation pending.**
> `docs/ocr-evaluation-generated.md` measures synthetic generated images only. Real-world OCR accuracy has **not** yet been validated against a collected dataset of >= 50 real packaged-food label photographs.

## 1. Dataset Requirements

Collect at least **50 real packaged-food label photographs** (`.jpg`, `.jpeg`, `.png`, or `.webp`) covering realistic capture conditions:

- Clean flat labels
- Curved bottles, cans, or pouches
- Glare / glossy foil packaging
- Low-light grocery aisles
- Small-print ingredient panels and bolded allergen statements (`Contains: ...`, `May contain ...`)

## 2. Manifest Format (`manifest.json`)

Place the photos in a directory (for example `data/ocr-real/`) and scaffold a starter `manifest.json`:

```bash
python -m app.evaluation.ocr_eval data/ocr-real --init-manifest
```

This creates `data/ocr-real/manifest.json` with one entry per image:

```json
{
  "description": "Real-world packaged food label photographs.",
  "cases": [
    {
      "image": "p01.jpg",
      "reference": "Wheat flour, sugar, palm oil, butter (milk), salt.",
      "allergens": ["gluten", "wheat", "milk"],
      "conditions": ["curved", "glare"],
      "notes": "Store-brand biscuit wrapper"
    }
  ]
}
```

- `reference`: exact ingredient statement as printed on the physical package (manually transcribed).
- `allergens`: expected allergen codes from the printed label (if omitted or `null`, the evaluator derives expected allergens from `reference` using the knowledge base).
- `conditions`: capture conditions for per-condition breakdown.

## 3. Running the Evaluation

Run inside the backend environment (where Tesseract OCR and dependencies are installed):

```bash
# Validate manifest schema, provenance, and duplicate/near-duplicate hashes:
python -m app.evaluation.ocr_eval data/ocr-real --validate

# Run OCR evaluation:
python -m app.evaluation.ocr_eval data/ocr-real --report docs/ocr-evaluation-real.md --json data/ocr-real/results.json
```

The report records:

- Real vs synthetic/fixture photo counts and human-verified counts
- Mean Character Error Rate (`CER`) and Mean Word Error Rate (`WER`)
- Normalized ingredient extraction precision & recall
- Allergen detection precision, recall (`allergen_recall`), false negatives, false positives, and count of photos missing an allergen
- Per-photo and P95 latency (`mean_latency_ms`, `p95_latency_ms`)
- Most frequent character confusions
