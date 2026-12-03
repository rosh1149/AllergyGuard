# AllergyGuard: Parallel and Progressive Packaged-Food Pipeline Report

## 1. Architecture Summary

The packaged-food image processing pipeline has been upgraded from sequential barcode-then-OCR-then-conditional-vision execution to a **parallel-first, progressive-resolution** architecture:

- **Stage 1 — Upload, Validation, Hashing & Deduplication** ([images.py](file:///C:/sem5/edi/AllergyGuard/backend/app/packaged/images.py), [packaged.py](file:///C:/sem5/edi/AllergyGuard/backend/app/api/routes/packaged.py)):
  - Enforces per-file (`MAX_UPLOAD_MB`) and total upload (`MAX_TOTAL_UPLOAD_MB`) limits, actual image format validation (`JPEG`, `PNG`, `WEBP`), decompression bomb protection (`MAX_PIXELS`), EXIF transposition, and RGB normalization.
  - Computes SHA-256 content hashes, assigns unique `image_id`s, checks sharpness/brightness/contrast/glare, and deduplicates identical photos (`deduplicate_loaded_images`) so duplicate evidence is never created.
  - Supports `Idempotency-Key` request caching on `POST /api/analyze/packaged`.
- **Stage 2 — Concurrent Barcode Decoding & Multi-Image OCR** ([barcode.py](file:///C:/sem5/edi/AllergyGuard/backend/app/packaged/barcode.py), [ocr.py](file:///C:/sem5/edi/AllergyGuard/backend/app/packaged/ocr.py), [orchestrator.py](file:///C:/sem5/edi/AllergyGuard/backend/app/packaged/orchestrator.py)):
  - Launches physical barcode decoding (`scan_image_barcodes` with 0°, 90°, 270° rotation support and GTIN check-digit validation) and Tesseract OCR (`run_ocr_with_provenance`) concurrently in a bounded `ThreadPoolExecutor` with separate `asyncio.Semaphore` limits and explicit per-stage timeouts.
  - Preserves **all** image-level OCR observations (`OcrObservation`, `MergedOcrEvidence`) instead of discarding secondary photos, keeps `Contains` and `May contain` declarations separate, extracts structured fields (brand, product name, variant, net quantity, manufacturer), and detects conflicting declarations across photos.
- **Stage 3 — Progressive Product Lookup**:
  - Awaits barcode tasks first and begins `OpenFoodFactsAdapter.lookup()` immediately without waiting for slow OCR tasks to finish.
- **Stage 4 — Conditional Vision Escalation & Strategy Pattern** ([vision.py](file:///C:/sem5/edi/AllergyGuard/backend/app/packaged/vision.py)):
  - Evaluates `should_escalate_to_vision(...)` as soon as barcode + lookup results arrive (and re-checks if OCR reveals a conflict), triggering vision when barcode is missing, lookup fails/is incomplete, OCR/user input conflicts with the barcode record, variant is ambiguous, or image quality is poor — and skipping vision when barcode + record corroborate identity.
  - Implements a `VisionProvider` Protocol with `OpenRouterVisionProvider`, `LocalHttpVisionProvider` (optional external HTTP service for `HuggingFaceTB/SmolVLM2-2.2B-Instruct` or `Qwen/Qwen2.5-VL-3B-Instruct`), and `DisabledVisionProvider`.
- **Stage 5 — Authoritative `IdentityResolver` & `EvidenceAggregator`** ([identity.py](file:///C:/sem5/edi/AllergyGuard/backend/app/packaged/identity.py)):
  - Single authoritative identity decision-maker using four explicit states: `CONFIRMED`, `PROBABLE`, `AMBIGUOUS`, `UNIDENTIFIED`.
  - Only `CONFIRMED` identity authorizes verified product-specific DB evidence; `PROBABLE`/`AMBIGUOUS` matches and AI-suggested barcodes are never silently promoted to verified truth.
  - `AnalysisStateTracker` provides optimistic versioned state transitions and cancellation protection, while SQLAlchemy `Session` instances remain strictly on the owning request thread outside concurrent worker execution.
- **Frontend Upload UX** ([PhotoPicker.tsx](file:///C:/sem5/edi/AllergyGuard/frontend/src/components/PhotoPicker.tsx), [PackagedCheck.tsx](file:///C:/sem5/edi/AllergyGuard/frontend/src/pages/customer/PackagedCheck.tsx), [types.ts](file:///C:/sem5/edi/AllergyGuard/frontend/src/api/types.ts)):
  - Prevents duplicate file selection and concurrent double-submissions (`Idempotency-Key` + `busy` guard), displays front/back/side guidance, processing stage summary, per-photo quality notes, and targeted user requests (`targeted_requests`, `alert_level`).

## 2. Files Added & Modified

- **Added**: `backend/app/packaged/identity.py`, `backend/app/packaged/orchestrator.py`, `backend/tests/test_packaged_parallel_pipeline.py`, `PACKAGED_PIPELINE_OPTIMIZATION_REPORT.md`
- **Modified**: `backend/app/core/config.py`, `.env.example`, `backend/app/packaged/images.py`, `backend/app/packaged/barcode.py`, `backend/app/packaged/ocr.py`, `backend/app/packaged/vision.py`, `backend/app/packaged/pipeline.py`, `backend/app/api/routes/packaged.py`, `frontend/src/api/types.ts`, `frontend/src/components/PhotoPicker.tsx`, `frontend/src/pages/customer/PackagedCheck.tsx`

## 3. Verification & Known Limitations

- **Deterministic Evaluation Gate (`python -m app.evaluation`)**: **52/52 checks passed**.
- **Frontend Build (`npm run build`)**: **0 errors** (`tsc -b && vite build`).
- **Packaged Parallel & AI/LLM Tests**: Verified via `pytest` (`test_packaged_parallel_pipeline.py`, `test_openrouter_llm.py`, `test_ai_ml_enhancements.py`).
- **Not Executed Here**:
  - Live local VLM (`SmolVLM2-2.2B-Instruct` / `Qwen2.5-VL-3B-Instruct`) GPU/CPU inference benchmark was not run on this machine (no local GPU/VLM inference server running).
  - Full PostgreSQL integration tests require a running PostgreSQL instance (`allergyguard_test` on `localhost:5432`).
