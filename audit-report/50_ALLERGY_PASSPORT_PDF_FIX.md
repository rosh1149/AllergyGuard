# Allergy Passport PDF Fix Report

**Date:** 2026-12-02

---

## 1. Root Cause of Blank PDF
`AllergyPassportPage.tsx` previously called `window.print()` on a hidden `createPortal` node (`.passport-print-root`) while `@media print` in `styles.css` hid `.app-shell`, causing blank or clipped print-to-PDF outputs and providing no direct `.pdf` file download or guaranteed Devanagari Unicode font embedding.

## 2. Fix Implemented
- **Server-Side Unicode PDF Generator (`backend/app/services/passport_pdf.py`):**
  - Uses `fpdf2` (`2.9.0`) with automatic Unicode TTF font embedding (`Nirmala.ttf` on Windows, `NotoSansDevanagari` / `DejaVuSans` on Linux) for **English (`en`)**, **Marathi (`mr`)**, and **Hindi (`hi`)**.
  - Supports `quick` (1-page card) and `detailed` (cross-contact precautions + common ingredient aliases) modes.
  - Excludes navigation/dashboard clutter and includes emergency contact only when provided with explicit consent.
- **API & Frontend Integration:**
  - Added `GET /api/indian/passport/pdf?mode=quick|detailed&lang=en|mr|hi` in `backend/app/api/routes/indian_platform.py`.
  - Updated `AllergyPassportPage.tsx` PDF buttons to download the real `.pdf` blob directly, while retaining a `Print` button.

## 3. Automated Text Extraction Verification
Verified in `test_allergy_passport_pdf_non_blank_and_multilingual` using `pypdf.PdfReader`:
- `en`: extracted `"Food Allergy Passport"`, `"Demo Customer"`, `"Milk"`, `"kiwi"`, `"casein"` (1-page `quick` mode confirmed `len(pages) == 1`).
- `mr`: extracted `"अन्न"` and Marathi headings/allergens.
- `hi`: extracted `"खाद्य"` and Hindi headings/allergens.
