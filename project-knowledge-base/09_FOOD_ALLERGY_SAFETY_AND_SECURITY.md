# 09 — Food-Allergy Safety and Security Audit

## 1. Allergen Decision Rules & Outcomes (`backend/app/engine/assess.py`, `rules.py`)
Every allergen in a user's profile (plus `other_allergens` found) receives one of four outcomes, evaluated in strict first-match order:

1. **`PRESENT` (`R1.present_ingredient`, `R1.present_declared`)**: Presence or declared allergen in an authoritative source (`label_text`, `label_ocr` with confidence >= `0.6`, `product_db` / `manufacturer` / `restaurant_verified` / `restaurant_unverified` with identity confidence >= `0.7`). Note: `fuzzy` and `semantic` matches produce `kind="candidate"`, never `"presence"`, so they cannot trigger `PRESENT` alone (`assess.py:231`).
2. **`POSSIBLE_CROSS_CONTACT` (`R2.cross_contact_declared`, `R2.cross_contact_candidate`)**: Any cross-contact record or precautionary statement (`"may contain..."`, `"made in a factory..."`).
3. **`UNKNOWN` (`R3.unverified_candidate`, `R3.possible_source`, `R4.free_from_claim`)**:
   - `R3`: Candidate evidence from unverified sources (`public_recipe`, `customer_suggestion`, `web_page`), low-confidence identity, `fuzzy`/`semantic` match, or `possible` concept relationship (e.g., `lecithin`, `vegetable oil`).
   - `R4`: Only a `"free-from"` claim mentions the allergen (never accepted as proof of absence).
4. **`NOT_LISTED_IN_VERIFIED_RECORDS` (`R5.not_listed_verified`)**: Reachable **only** when `absence_supported` is True — requiring >= 1 `ABSENCE_CAPABLE` source (`label_text`, `label_ocr`, `product_db`, `manufacturer`, `restaurant_verified`) that is identified (`>= 0.7`), complete, readable (`>= 0.6`), non-empty, fresh (`<= 365d` restaurant / `<= 1095d` product), has zero unresolved/incomplete ingredients, and has no unresolved `ingredient_difference` conflict.
5. **`UNKNOWN` (`R6.absence_not_supported`)**: Default fallback with blocker (`B.no_eligible_source` or `B.list_mismatch`).

**Never Safe:** No code path returns `"safe"` or guarantees allergen absence.

## 2. LLM & AI Safety Boundaries
- **Cannot alter outcomes, evidence, confidence, or records:** `OpenRouterService` (`backend/app/core/llm.py`) is never called inside `assess()` or `_decide()`.
- **Explanation Guardrail (`backend/app/engine/explain.py`):** `_acceptable()` rejects any LLM explanation matching `_FORBIDDEN` (e.g., `"safe to eat"`, `"allergen-free"`, `"no risk"`, `"harmless"`, `"proven absent"`, `"guarantee"`) or omitting any user allergen or contradicting its outcome (`_clause_matches_outcome()`), falling back to `template_explanation()`.
- **Vision Guardrail (`packaged/identity.py:147`):** AI-suggested `barcode_digits` are explicitly ignored as physical barcodes; only `CONFIRMED` identity authorizes product-specific DB evidence.
- **Prompt Injection Defense (`sources/web.py:8`):** Web/manufacturer page HTML is parsed deterministically without passing raw HTML to an LLM.

## 3. Security, Privacy & Authorization Controls
- **Passwords & JWT (`core/security.py`):** `bcrypt` password hashing; HS256 JWTs requiring `exp` and `sub` (`alg: none` rejected). **Limitation:** No token revocation list; tokens remain valid until expiry (`JWT_EXPIRE_MINUTES=1440`).
- **RBAC & Tenant Isolation (`api/deps.py`):**
  - `CurrentCustomer` blocks `restaurant`, `reviewer`, `admin`.
  - `CurrentReviewer` allows `reviewer` and `admin`.
  - `CurrentAdmin` blocks `customer`, `restaurant`, `reviewer`.
  - `RestaurantAccess` (`ANY_MEMBER`, `EDITORS`, `OWNERS`) returns `404` for non-members to prevent restaurant ID enumeration.
- **Privacy & PII (`observability.py`, `core/geo.py`):**
  - Photos are processed in memory and **never** persisted.
  - Customer GPS coordinates travel in `POST /api/public/restaurants/search` body only, are never stored or logged.
  - Structured logs omit names, emails, allergy profiles, and ingredient text.
- **Upload Hardening (`packaged/images.py`, `routes/packaged.py`):** Max 3 photos, `10 MB` per file, `25 MB` total, JPEG/PNG/WebP only, `MAX_PIXELS = 60_000_000` decompression-bomb check before decoding.
- **Security Headers (`observability.py`):** `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`.
- **Single-Process Limitations:** Login throttling (`5` failures -> `15 min` lockout), photo-job semaphores, and WebSocket rooms are per-process memory (not shared across multiple workers).
- **Important Distinction:** Software safety tests (`test_locked_safety_spec.py`, `52/52` release gate) verify **software rule adherence**, NOT clinical efficacy or real-world food safety.
