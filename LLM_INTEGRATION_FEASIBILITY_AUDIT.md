# AllergyGuard LLM Integration Feasibility Audit

**Audit date:** 2026-12-02
**Scope:** Source-code audit only; no project code was changed for this investigation.

## Executive conclusion

**Yes, a useful LLM layer can be integrated through a genuinely free API or free local/runtime option, provided the LLM remains advisory and the deterministic engine remains authoritative.**

The safest first implementation is:

1. Replace or supplement the existing Anthropic-only explanation call with a provider-neutral LLM adapter.
2. Keep `assess()` and every existing four-outcome rule unchanged.
3. Add strict structured-output validation and deterministic fallback.
4. Use **Gemini Developer API free tier** as the primary hosted provider.
5. Use **local Ollama** as the offline/demo fallback. If Ollama is not suitable for the deployed server, use Groq as a conditional hosted fallback only after verifying the account-specific free/developer allowance.

Do not implement free-API calls inside `assess()`, or allow them to create/rewrite evidence, outcomes, confidence, sources, warnings, or recipe records.

## 1. Existing implementation audit

### 1.1 OCR and ingredient text extraction

| Item | Finding |
|---|---|
| Path | `backend/app/packaged/ocr.py` |
| Functions | `run_ocr()`, `clean_ocr_artifacts()`, `extract_ingredient_section()` |
| Implementation | Tesseract through `pytesseract`; image preprocessing from `backend/app/packaged/images.py`; `--psm 6`; mean word confidence; labels extracted around an ingredient heading and stopped at nutrition/storage/manufacturer markers |
| Status | **Fully implemented for the intended deterministic workflow** |
| Technology | External executable ML/OCR engine, not an LLM |
| Used by | `PackagedCheckPage` via `POST /api/analyze/packaged` |

The OCR text is returned in `PackagedAnalysisOut.label.ingredients_text`, exposed in the packaged-check details and navigable to text check. Raw OCR can be preserved by the pipeline, but the current `LabelInfo` is a representation of the extracted ingredient statement, not a database-preserved immutable raw-vs-normalized pair.

There is no LLM OCR implementation. OCR availability gracefully becomes unavailable with no text and low confidence.

### 1.2 OCR correction and text normalization

| Item | Finding |
|---|---|
| Paths | `backend/app/engine/normalize.py`, `backend/app/engine/text.py`, `backend/app/seed/spelling_data.py` |
| Functions | `clean()`, `_ocr_variants()`, `ocr_correct()`, `apply_spelling()`, `parse_ingredients()`, `_normalize_ingredients()`, `normalize_ingredients()` |
| Implementation | Cleaning, Tesseract-confusion correction, reviewed spelling variants, exact alias lookup, compound parsing, known-word/unknown-word logic |
| Status | **Fully implemented** |
| Technology | Deterministic rules plus RapidFuzz and optional semantic similarity |
| Used by | Packaged, text, and restaurant evidence preparation through the shared engine |

OCR correction is label-only (`ocr=True`) and only accepts a correction under conservative rules. The normalizer's safety invariant is explicit: uncertain guesses may add an allergen finding, never remove an allergen or turn unknown text into a harmless outcome.

Raw text is retained in `NormalizedIngredient.original`; normalized text is in `text`; `corrections`, `suggestion`, `candidates`, `needs_confirmation`, and unresolved reasons are also retained.

### 1.3 RapidFuzz and fuzzy matching

| Item | Finding |
|---|---|
| Path | `backend/app/engine/normalize.py` |
| Functions | `fuzzy_candidates()`, `fuzzy_correct()`, `_normalize_ingredients()` |
| Implementation | RapidFuzz `fuzz.ratio`; phrase threshold 90, word threshold 88, minimum length 5, required margin 3 by default |
| Status | **Fully implemented and configurable** |
| Technology | RapidFuzz deterministic fuzzy string matching |
| Used by | Shared ingredient normalization for every evidence source |

Whole-name and single-word matches are only accepted when they beat a configurable runner-up margin. A fuzzy match is tagged `needs_confirmation=True` and its confidence is lowered.

### 1.4 Ingredient aliases, synonyms, and compound parsing

| Item | Finding |
|---|---|
| Paths | `backend/app/engine/knowledge.py`, `backend/app/engine/normalize.py`, `backend/app/seed/allergen_data.py`, `backend/app/seed/concept_data.py`, `backend/app/seed/spelling_data.py` |
| Functions/classes | `KnowledgeBase.match()`, `KnowledgeBase.match_concepts()`, `KnowledgeBase.resolve_item()`, `parse_ingredients()` |
| Implementation | Allergen synonym/exclusion terms, concept aliases, homonyms, nested brackets/parentheses, headers, source qualifiers, class labels, open-ended/incomplete lists |
| Status | **Fully implemented** |
| Technology | Versioned database-backed knowledge base plus deterministic parsing |
| Used by | All product, text, and restaurant analyses |

Alias resolution is not LLM-based. Concept aliases and relations are approved database/KB objects; the current resolution caches and KB-version metadata are part of the assessment.

### 1.5 FoodOn concepts and ontology/graph relationships

| Item | Finding |
|---|---|
| Paths | `backend/app/engine/knowledge.py`, `backend/app/seed/concept_data.py`, `backend/app/models/knowledge.py`, `backend/scripts/map_foodon.py` |
| Functions/classes | `ConceptInfo`, `AllergenPath`, `KnowledgeBase.allergen_paths()`, `KnowledgeBase.resolve_item()` |
| Implementation | Concept-to-concept and concept-to-allergen directed relationships such as `derived_from`, `is_a`, `contains_component`, `is_source_of`, `associated_with_allergen`, `protein_of`, and `is_regulated_as`; definite/possible certainty |
| Status | **Fully implemented; FoodOn mappings are included where verified** |
| Technology | Stored ontology/graph and deterministic traversal |
| Used by | Shared normalization and assessment, knowledge endpoints, and every result that exposes concept evidence |

FoodOn IDs are attached to concepts and carried into evidence and explanations. Relationship traversal has a maximum depth and caches paths.

### 1.6 Evidence collection, source reliability, and conflict detection

| Item | Finding |
|---|---|
| Paths | `backend/app/engine/types.py`, `backend/app/engine/assess.py`, `backend/app/sources/base.py`, `backend/app/sources/*.py` |
| Functions/classes | `SOURCE_POLICY`, `_prepare()`, `_collect()`, `_conflicts()`, `SourceAdapter`, `AdapterStatus` |
| Implementation | Source classes and policies determine whether presence and absence are supported; completeness, OCR confidence, identity confidence, freshness and verification are checked; declaration mismatches, allergen disagreements, ingredient-list mismatches, ingredient differences and cross-contact disagreements are detected |
| Status | **Fully implemented** |
| Technology | Deterministic policy and evidence fusion |
| Used by | Every analysis pipeline and history/result objects |

Remote external sources have retry, backoff, circuit-breaker and health support in `SourceAdapter`. The engine keeps the cautious finding and blocks absence on conflicts.

### 1.7 Deterministic allergen decision engine

| Item | Finding |
|---|---|
| Paths | `backend/app/engine/assess.py`, `backend/app/engine/rules.py`, `backend/app/engine/types.py` |
| Functions/classes | `_decide()`, `assess()`, `Outcome`, `Outcome` severity and source policy |
| Implementation | Fixed first-match rule order yields `PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, or `NOT_LISTED_IN_VERIFIED_RECORDS` |
| Status | **Fully implemented** |
| Technology | Deterministic rules |
| Used by | Text, packaged, and restaurant workflows |

The overall outcome is the most severe result for the user's allergens. Missing evidence never becomes safe. NOT LISTED means only that the allergen was not found in the eligible complete, fresh, reliable verified records.

### 1.8 Plain-language explanation

| Item | Finding |
|---|---|
| Paths | `backend/app/engine/explain.py`, `backend/app/engine/service.py`, `frontend/src/components/ResultView.tsx` |
| Functions/classes | `template_explanation()`, `_llm_payload()`, `_acceptable()`, `llm_explanation()`, `add_explanation()` |
| Implementation | Deterministic template is always available. Optional Claude rewrites a JSON representation of the finished structured assessment |
| Status | **Fully implemented with optional LLM enhancement** |
| Technology | Anthropic Claude API; deterministic fallback |
| Used by | `ResultView` on packaged, restaurant, text, and history pages |

`explanation_source` is `"template"` or `"llm"`; grounding metadata is returned. `_acceptable()` rejects empty text, safety claims and explanations that omit any customer's allergen name. It is not a complete semantic proof against every unsupported claim, but it is a useful guard.

### 1.9 Restaurant staff question generation

| Item | Finding |
|---|---|
| Paths | `backend/app/restaurant/fallback.py`, `backend/app/services/indian_platform.py`, `backend/app/api/routes/indian_platform.py`, `frontend/src/pages/indian/ToolsPages.tsx`, `frontend/src/pages/customer/RestaurantCheck.tsx` |
| Functions | `staff_questions()`, `generate_restaurant_questions()`, `restaurant_questions()` |
| Implementation | Deterministic question banks by allergen and language, plus dish-specific preparation questions and a disclaimer |
| Status | **Fully implemented deterministically** |
| Technology | Deterministic templates/database review data |
| Used by | Restaurant analysis and the Indian question-assistant tool |

There is no LLM question generation currently. The restaurant analysis returns deterministic questions derived from the assessment outcomes and a few hidden-source examples.

### 1.10 Existing Claude, OpenAI, Gemini, and other LLM integrations

| Integration | Path | Status and purpose |
|---|---|---|
| Anthropic Claude shared client | `backend/app/core/llm.py` | Optional API client using `ANTHROPIC_API_KEY`; default model setting is `"claude-opus-5-5"` |
| Explanation | `backend/app/engine/explain.py` | Claude rewrites an already-finished assessment |
| Packaged product vision | `backend/app/packaged/vision.py` | Claude vision identifies printed brand/product/variant/size as an identification suggestion |
| Restaurant dish vision | `backend/app/restaurant/vision.py` | Claude vision suggests a common dish or exact menu choice |
| Public recipe fallback | `backend/app/restaurant/fallback.py` | Claude web search gathers common public recipe ingredients and source URLs |

No OpenAI, Gemini or Groq SDK integration exists in source. The Anthropic dependency is in `backend/requirements.txt`; it is optional at runtime because all consumers fall back when no key exists or the API fails.

There is a separate local ML/semantic component in `backend/app/engine/semantic.py`: optional SentenceTransformer embeddings with a NumPy TF-IDF fallback. This is ML similarity, not an LLM, and any allergen-bearing semantic match still requires confirmation.

## 2. Current architecture and request flow

```text
React/Vite frontend
  |
  +-- /check/packaged --> POST /api/analyze/packaged
  +-- /check/restaurant -> POST /api/analyze/restaurant
  +-- /check/text -------> POST /api/analyze/text
  +-- /tools/questions -> POST /api/indian/restaurant-questions
  +-- Restaurant dashboard --> /api/restaurants/{id}/menu and /ingredients/check
  |
FastAPI routes
  |
  +-- packaged pipeline
  |     OCR / barcode / Open Food Facts / vision / LabelInfo
  +-- restaurant pipeline
  |     dish match / restaurant records / public recipe candidates
  +-- text pipeline
  |
Shared engine service
  |
  +-- load KnowledgeBase from PostgreSQL
  +-- normalize OCR/text
  +-- collect EvidenceSource records
  +-- detect conflicts
  +-- assess() -> fixed outcomes
  +-- add_explanation()
        |
        +-- Claude optional
        +-- deterministic template fallback
  |
PostgreSQL: assessments, sources, recipes, KB, audit records
```

The backend is synchronous FastAPI route functions backed by SQLAlchemy. It has httpx, but the LLM calls currently use the Anthropic SDK synchronously in request threads. The existing external-source adapter layer has timeouts, retries and circuit breakers. It is not currently a reusable LLM-provider interface.

API keys are server environment variables through Pydantic Settings:

- `LLM_PROVIDER`
- `ANTHROPIC_API_KEY`
- `LLM_MODEL`
- external source keys for web search

`render.yaml` declares Anthropic and leaves the key as a Render secret. Docker Compose consumes `.env`. Frontend environment variables are not used for provider credentials.

No database migration is required for explanation or question enhancements. Optional logging of provider/model/status may be stored in existing assessment trace or new audit fields, but that is not necessary for a first implementation.

## 3. Existing AI/ML/LLM functionality

| Capability | Implemented | Provider/model | Safety role |
|---|---:|---|---|
| Tesseract OCR | Yes | Tesseract/pytesseract | Text extraction only |
| Optional dense embeddings | Yes | SentenceTransformer or NumPy TF-IDF | Similarity suggestions only |
| Claude explanations | Yes | Anthropic | Rephrases finished assessment |
| Claude packaged vision | Yes | Anthropic | Product identification suggestion |
| Claude restaurant vision | Yes | Anthropic | Dish/menu identification suggestion |
| Claude public recipe web search | Yes | Anthropic web-search tool | Candidate ingredients and sources only |
| OpenAI | No | N/A | N/A |
| Gemini | No | N/A | N/A |
| Groq | No | N/A | N/A |
| Local Ollama | No | N/A | N/A |

## 4. Recommended LLM integration points

### A. Packaged Food: Ingredient Interpretation

**Existing implementation**

- OCR: `extract_ingredient_section()` returns an ingredient statement and heading/cleaning metadata.
- Normalization: `normalize_ingredients()` parses the text, OCR-corrects, spell-normalizes, fuzzy-matches, and resolves compounds and ontology concepts.
- The current pipeline sends normalized evidence to `_prepare()` and `assess()`.

**Proposed LLM role**

- Given only the raw OCR text and a small allowed task schema, identify likely ingredient boundaries and uncertain corrections.
- Return explicit suggestions only, e.g. `"possible_corrections"`, `"possible_compounds"`, `"confidence"` and `"reason"`.
- Never choose a final allergen, source or outcome.

**Exact integration location**

- Add an adapter in `backend/app/core/llm.py`.
- Add a Pydantic result model and call in `backend/app/packaged/pipeline.py`, after OCR extraction and before normalizer input.
- Preserve `OcrResult.text` and `IngredientSection.ingredients_text` unchanged.
- Store or expose both original and suggested text in `LabelInfo` or a new suggestions field.
- Feed suggestions into normalization as a separate candidate pass, never by replacing raw OCR evidence.
- Run existing `normalize_ingredients(kb, raw_text, ocr=True)` first; apply LLM suggestions only to unresolved/candidate items that the deterministic engine still understands.

**Frontend**

- `frontend/src/pages/customer/PackagedCheck.tsx`
- `frontend/src/components/ResultView.tsx`
- Optional display: "OCR text", "suggested interpretation", "confirm correction".

No automatic save or evidence conversion is required. No result/outcome should change until staff or the user confirms a correction and the deterministic pipeline reruns.

**Required changes**

- Provider-neutral LLM service and provider-specific adapter.
- One new strict JSON schema.
- Optional response fields in `LabelInfo`/frontend types.
- No database change for an initial implementation.

**Risks**

- Hallucinated ingredients or boundaries.
- Invented source/allergen claims.
- Unsupported corrections that remove uncertainty.
- OCR sensitive data being sent to hosted providers.

**Safeguards**

- Send only OCR text, never account/allergy profile or images.
- Preserve raw text immutably.
- Suggestions never set `needs_confirmation=False`.
- Run the deterministic normalizer and evidence engine afterward.
- Reject any text not matching the allowlist or schema.
- Require confirmation before a correction is considered for evidence.

**Complexity:** Medium, 3-5 engineering days including adversarial tests.

**Recommendation:** Implement after explanation enhancement. It is useful, but has the highest safety and UX complexity of the four.

### B. Plain-Language Explanation

**Existing implementation**

- `template_explanation()` is deterministic.
- `llm_explanation()` receives `_llm_payload()` from `add_explanation()`.
- Claude output is rejected for omitted allergens or known safety claims.

**Proposed LLM role**

- Rephrase only the already-computed `AnalysisResult`.
- Use a provider-neutral JSON payload and structured text response.
- Optionally shorten, translate or improve clarity.

**Exact integration location**

- `backend/app/core/llm.py`: provider-neutral client factory.
- `backend/app/engine/explain.py`: provider-independent call, schema and validation.
- `backend/app/engine/service.py`: unchanged call chain.

**Frontend**

- Existing `frontend/src/components/ResultView.tsx`
- Update grounding labels/provider-neutral source metadata.
- No new endpoint is necessary; explanation is returned in the existing analysis responses.

**Required changes**

- Replace Anthropic-specific call logic with provider interface.
- Configure Gemini/Groq/Ollama.
- Update `explanation_source` and grounding mode values if provider-neutral metadata is desired.
- No database change required.

**Risks**

- Unsupported claims.
- Omitted outcomes/allergens.
- Weakening warnings or "not listed" disclaimer.
- Provider output latency.

**Safeguards**

- Payload contains only structured assessment facts, not independent source lookup.
- Revalidate all allergens/outcome labels and forbidden safety language.
- Keep template fallback for missing key/429/timeout/provider outage/invalid output.
- Never let a generated explanation mutate `AnalysisResult.your_allergens`, `outcomes`, `conflicts`, or `limitations`.

**Complexity:** Low to medium, 1-3 engineering days.

**Recommendation:** Implement first. It fits existing architecture and already has the strongest fallback and tests.

### C. Restaurant: Ask the Staff Questions

**Existing implementation**

- Registered restaurant analysis: `staff_questions()` in `backend/app/restaurant/fallback.py`.
- Indian assistant: `generate_restaurant_questions()` in `backend/app/services/indian_platform.py`.
- Frontend displays questions and disclaimers.

**Proposed LLM role**

- Rephrase/order questions based on dish name, selected recipe evidence, customer allergens and existing verified/unverified evidence.
- Add contextual questions for relevant sauce, oil, marinade, garnish or cross-contact risks.

**Hard boundary**

- The LLM may not infer that an ingredient exists or that the restaurant uses it.
- It may only ask staff to confirm categories present in the supplied evidence or a generic ask-the-staff prompt.

**Exact integration location**

- Add question-generation method to centralized LLM service.
- Add optional provider call in `staff_questions()` or a provider-neutral helper beside it.
- Add optional provider call in `generate_restaurant_questions()` for the separate Indian tool.
- Keep existing deterministic lists and merge/deduplicate LLM suggestions.

**Frontend**

- `frontend/src/pages/customer/RestaurantCheck.tsx`
- `frontend/src/pages/indian/ToolsPages.tsx`
- No new endpoint needed for the restaurant page; question assistant is an existing POST endpoint.

**Required changes**

- New strict response schema containing only question strings and allergen codes from an allowlist.
- Ensure dish and evidence context is supplied. Never supply a customer profile beyond current allergen names/codes.
- No database change required.

**Risks**

- Invented recipe ingredients.
- Answers instead of questions.
- "This dish does not contain X" claims.
- Over-specific legal/medical advice.

**Safeguards**

- Send no instruction to answer.
- Output must be questions.
- Validate every allergen code against the known set.
- Reject unsupported ingredient nouns not explicitly present in evidence or generic hidden-source categories.
- Preserve deterministic disclaimer and deterministic question fallback.

**Complexity:** Low to medium, 2-3 engineering days.

**Recommendation:** Good second integration once provider/explanation infrastructure exists.

### D. Restaurant Recipe Assistance

**Existing implementation**

- Staff enter recipe ingredients and allergen/cross-contact records in `RecipeEditor`.
- `suggest()` calls `POST /api/restaurants/{rid}/ingredients/check`.
- That endpoint currently uses deterministic KB term matching only.
- `create_version()` stores staff-confirmed recipe versions and creates immutable snapshots.

**Proposed LLM role**

- Interpret staff-pasted recipe text, propose ingredient normalization, compound splitting, notes and candidate allergen codes.
- Present suggestions in the editor for explicit staff confirmation.

**Exact integration location**

- Add a provider-neutral draft-assistance function.
- Add a new POST endpoint such as `/api/restaurants/{restaurant_id}/recipe-assist` or extend `/ingredients/check`.
- Implement in `backend/app/api/routes/restaurants.py` and a new service under `backend/app/services/`.
- `frontend/src/pages/dashboard/RecipeEditor.tsx` consumes the response.
- Keep `create_version()` unchanged as the save authority.

**Required changes**

- Strict Pydantic schema for draft ingredients and candidate allergens.
- Staff role authorization and optional tenant isolation.
- Frontend preview/accept/reject controls.
- No database change for suggestions; any accepted result still creates a normal versioned recipe.

**Risks**

- Staff may accept invented ingredients or incorrect allergen codes.
- Compounds may be split incorrectly.
- An LLM may be mistaken for recipe verification.
- Text is operationally sensitive and may become provider training data on unpaid tiers.

**Safeguards**

- Suggestions never update state or allergen records automatically.
- Staff must confirm every change.
- Re-run deterministic KB/warning logic through `warnings_for()` and `check_ingredients`.
- Never mark an accepted recipe verified unless the existing staff verification workflow does so.
- Do not save provider provenance as verified recipe evidence.

**Complexity:** Medium, 3-5 engineering days.

**Recommendation:** Useful but optional. It should not be attempted before A/B/C safety patterns are established.

## 5. Comparison table

| Feature | Currently implemented | Proposed LLM role | Keep existing logic? | Required changes |
|---|---|---|---|---|
| OCR/Tesseract extraction | Tesseract; deterministic section extraction | No OCR replacement initially; optional interpretation of OCR text | Yes | Centralized optional adapter; preserve raw text |
| OCR correction/normalization | Deterministic cleaning, spelling, OCR variants, RapidFuzz, compounds | Suggest corrections/boundaries only | Yes, as authoritative normalizer | Candidate-only fields and rerun existing normalizer |
| RapidFuzz matching | Fully implemented | None required | Yes | None |
| Aliases/synonyms/ontology | DB KB and deterministic graph | None required | Yes | None |
| FoodOn mapping | Stored concepts and IDs | None required | Yes | None |
| Evidence/source reliability | Deterministic source policies, freshness, completeness | None required | Yes | None |
| Conflict detection | Deterministic mismatch/disagreement rules | None required | Yes | None |
| Final allergen decision | Fixed rules producing four outcomes | None | Yes, completely unchanged | None |
| Plain-language explanation | Deterministic template plus Claude | Rephrase/translate structured result | Yes; LLM is presentation only | Provider-neutral adapter and validation |
| Staff questions | Deterministic templates and Indian dish questions | Contextual rephrasing, no invented facts | Yes; deterministic fallback | Strict question allowlist and evidence payload |
| Restaurant recipe assistance | Staff editor plus deterministic ingredient allergen check | Draft suggestions | Yes; staff confirmation and deterministic save | New optional endpoint/UI controls |
| Public recipe discovery | Claude web search candidate evidence | Could remain an existing Claude-specific feature | Yes; never verified evidence | Provider-neutral web/tool support if extended |
| Product/dish vision | Claude vision identification | Optional provider-neutral vision | Yes; identity remains confidence-gated | Provider adapter; no recipe/allergen output |

## 6. Free provider comparison

Provider claims below are based on live official documentation fetched 2026-12-02. Exact account quotas change and must be checked in the provider console before deployment.

| Provider | Genuinely free option? | API key | Actual limits | Rate/model availability | Student/project use | Credit card | Structured JSON | Live demo suitability |
|---|---|---|---|---|---|---|---|---|
| Gemini Developer API | **Yes: free tier exists** for limited models | Yes | Free input/output tokens; exact RPM/RPD/TPM vary by model/account and are shown in AI Studio. The official live rate-limit page states quotas are dynamic and not guaranteed. | Selected models; free models may be limited and can change; high-tier models not free | Terms permit professional/business developer use, but unpaid quota sends submitted content for Google's product and ML improvement and says not to submit sensitive/confidential data | Not verifiable from the static docs; avoid claiming "no card" | Gemini supports JSON Schema/Pydantic structured output | Good for low-volume student demo; quota volatility and data-use terms are drawbacks |
| Groq Developer API | **Potentially free developer access, but exact free allowance is not unambiguously documented** | Yes | Official docs expose account-specific limits and RPD/RPM/TPM/TPD; static model docs show developer-plan limits/prices. A public current free allowance was not verifiable | Fast Llama, GPT-OSS and Qwen-style text models; availability and limits change | Developer use is plausibly permitted, but terms/pricing must be reviewed for the deployed use case | Not verifiable from static docs | Supports strict structured outputs on select models; Pydantic/JSON Schema patterns exist | Potentially excellent speed and JSON; not recommend until exact free tier/credit state is confirmed in console |
| Anthropic Claude | Existing integration, but no confirmed permanent free API tier | Yes | Paid API use | Broad text/vision/tool support | Paid API; not suitable for the no-payment requirement | Typically billing required | Strong parsed Pydantic output in current SDK | Not a genuinely free fallback |
| Hugging Face Inference Providers | Not genuinely free for general inference; free accounts have no included inference credits | Yes/token | Pay-as-you-go credits required; PRO includes limited general compute credits | 200+ provider models, but routing and availability vary | Possible for projects that purchase credits; not no-pay | Credits/payment required beyond free account | Provider-dependent; OpenAI-compatible where supported | Not suitable as a guaranteed free live demo |
| Other temporary-credit services | Not count as genuinely free | Usually | Trial/credit limited | Variable | Often restricted | Often required | Variable | Not recommended |
| Ollama local | **Yes: software/runtime is free** | No | No hosted quota; limited by local RAM, CPU/GPU, model size | 1B-20B+ models; model licenses vary | Generally suitable for a local student demo if the model license permits | No | Validate with Pydantic/JSON parsing; no provider hard-constraint guarantee | Excellent private/offline fallback for a laptop demo, poor for no-GPU Render deployment |

### Provider details

#### Gemini

- Official free tier: yes.
- API key: required.
- Free limits: free tier exists, but exact model limits are account/project-specific and dynamic. The rate-limit page confirms RPM, TPM and RPD dimensions and midnight-Pacific RPD reset.
- Commercial/student use: the terms permit professional/business developer use, but the model terms restrict clinical use and require age/regional compliance.
- Free-tier privacy: submitted content can be used to improve Google products and human reviewers may read/process it. For this application, send no patient data or allergy profiles beyond the information already necessary to answer; no raw account identifiers, only structured assessment fields.
- Credit card: cannot be verified as universally required or not required from the static page.
- Structured JSON: supported.
- Expected volume: suitable for low-volume demos and small student cohorts, not guaranteed for a public live app.
- Live-demo limitation: free capacity can vary, models change, and 429/quota/region behavior must be handled.

#### Groq

- Official free/developer starting point: account has developer access, but exact free usage quota, monthly allowance and card requirement could not be conclusively verified from the static official pages.
- API key: required.
- Limits: account-specific RPD/RPM/TPM/TPD; official table and headers show many developer plan limits, but these should not be described as a free allowance.
- Commercial/student use: must follow current developer terms and account plan.
- Structured JSON: strict mode is supported on select models, including GPT-OSS and Qwen in the live docs.
- Live demo: excellent speed and low latency if an account with usable quota is available.
- Limitation: model availability, developer-plan access and free quota are account-dependent.

#### Local Ollama

- No API cost or API key.
- Suitable hardware: a 3-8B text model can work on a modern 16 GB laptop or low-end GPU, but 3-8B generation is slow on CPU and requires several GB of memory.
- Server deployment: unsuitable for Render's free CPU-only web service unless the app already has an external GPU host.
- Docker deployment: an Ollama sidecar can run locally; it must not be the only copy of the safety-critical engine.
- Structured output: use JSON prompt plus Pydantic; not provider-constrained on every model.

## 7. Recommended primary and fallback providers

**Primary: Gemini Developer API free tier**

Reasons:

- A genuine free API tier is explicitly documented.
- OpenAI-compatible interface is available, enabling a provider-neutral HTTP service.
- Structured JSON is supported.
- Fast Flash-class/lite models may be practical for short text/JSON tasks.

Before implementation, pin a currently available free-tier model through account settings and verify exact RPM/RPD/TPM. Do not use model names found in old source or README assumptions.

**Fallback hosted provider: Groq, conditional**

Groq is the fallback for latency and JSON because it supports OpenAI-compatible endpoints and strict structured outputs on selected text models. However, exact free allowance and account billing requirements must be verified in the user's account. If no verified free allowance exists, do not configure it as a cost-free fallback.

**Operational fallback: local Ollama**

For an in-person demo with no network or exhausted quota, Ollama is a zero-API-cost fallback on a capable laptop. The deployed server should still continue with deterministic template/existing logic rather than depend on an Ollama service.

If Anthropic remains configured, it can stay as an existing secondary adapter, but it must not be presented as genuinely free.

## 8. Proposed architecture diagram

```text
Analysis request
  |
  +--> Existing pipeline and deterministic engine
  |      OCR -> normalize -> KB/ontology -> evidence -> conflicts -> assess()
  |
  +--> Optional LLM adapter
         |
         +-- Gemini (free tier)
         +-- Groq (only if verified free/developer quota)
         +-- Ollama (local/offline)
         +-- Anthropic (legacy/paid adapter)
         |
         +-- structured Pydantic request/response
         +-- timeout / retry / 429 handling
         +-- circuit breaker
         +-- invalid JSON and unsupported claim rejection
  |
  +--> Validation boundary
         |
         +-- Preserve assessment outcomes
         +-- Preserve evidence/sources/conflicts/warnings
         +-- Deterministic template/question fallback
```

The centralized service should expose provider-independent operations such as:

- `rewrite_explanation(structured_assessment) -> text`
- `interpret_ocr(raw_text, known_vocab) -> suggestions`
- `generate_staff_questions(structured_context) -> questions`
- `assist_recipe_draft(structured_recipe_context) -> suggestions`

No method should accept or return `Outcome`, evidence, or final safety decisions.

## 9. Safety and validation strategy

### Unchanged deterministic components

The following must remain untouched:

- `_decide()` and `assess()`
- `SOURCE_POLICY`
- `_collect()`, `_conflicts()` and `_prepare()`
- freshness, completeness and confidence gates
- allergen hierarchy and source verification
- the fixed `PRESENT`, `POSSIBLE_CROSS_CONTACT`, `UNKNOWN`, and `NOT_LISTED_IN_VERIFIED_RECORDS` outcomes
- safety warnings and limitations
- questions/disclaimer fallback

An LLM must not change these because:

1. It may hallucinate ingredient relations or source reliability.
2. It cannot independently verify provenance or identity.
3. It may optimize fluency rather than safety.
4. Hosted models can be unavailable or change behavior.
5. Free-tier privacy and data retention may be unsuitable for user allergy information.

### Explanation validation

- Require every user's allergen name and outcome label to remain in the output.
- Reject forbidden safe/allergen-free/no-risk language.
- Reject any new ingredient/source/allergen that does not exist in the structured payload.
- Reject if conflict or limitation lists are omitted.
- Require template fallback on invalid or incomplete output.

### Ingredient validation

- Preserve raw OCR text.
- Mark every correction/suggestion as unverified.
- Never set evidence verification from an LLM response.
- Re-run the deterministic normalizer.
- Do not allow suggestions to remove unresolved text or unknown words.
- Require confirmation for any applied correction.

### Unsupported claim handling

- Parse JSON strictly.
- Validate with Pydantic.
- Reject provider-specific extra fields.
- Compare allowed allergens against the deterministic KB profile.
- Compare suggested ingredient names against no provider-invented evidence rule.
- For recipe drafts, ingredient/allergen changes are suggestions only until staff confirms and saves.

### Fallback matrix

| Failure | Required behavior |
|---|---|
| No API key | Existing deterministic template/questions/normalizer |
| Quota/rate limit | Existing deterministic template/questions/normalizer |
| Provider unavailable | Existing deterministic template/questions/normalizer |
| Timeout | Existing deterministic template/questions/normalizer |
| Invalid JSON | Reject and use deterministic fallback |
| Schema mismatch | Reject and use deterministic fallback |
| Unsupported claim | Reject whole LLM enhancement |
| Hallucinated ingredient/source | Reject suggestion; keep raw OCR |
| Provider switches model | No safety logic should rely on model identity |

## 10. Risks, limitations, and deployment considerations

- **Hosted data privacy:** free Gemini tier terms permit Google to use submitted content to improve products; send only sanitized structured data.
- **Per-account quotas:** free usage is dynamic and may not survive a shared demo.
- **Latency:** synchronous LLM calls can lengthen `/analyze` responses. Use a 5-15 second timeout and keep assessment work first.
- **Async support:** routes are synchronous and Anthropic calls are blocking. The LLM service can use `httpx.AsyncClient` only if routes are converted to `async def`, or use `run_in_threadpool` for a minimal change. It must not block the database session.
- **No API key:** currently supported everywhere by deterministic fallbacks.
- **Provider switching:** keep keys and model names in environment variables.
- **Prompt injection:** OCR text and public recipes are untrusted input. All prompts must be instruction-resistant and schema constrained.
- **Public recipe search:** remains candidate evidence and must never become verified evidence.
- **Vision:** product/dish guesses remain identity suggestions, not allergen facts.
- **Recipe assistants:** must not bypass staff verification or role authorization.
- **Current Docker/Render deployment:** no GPU; local models are not practical as the production server. Hosted free tier or deterministic fallback is the viable deployed plan.
- **Database:** no migration is required for explanations, OCR suggestions or questions. Add storage only if suggestions or LLM provenance need audit/reopening.

## 11. Implementation complexity and realistic time estimate

| Phase | Scope | Estimate |
|---|---|---|
| Provider-neutral foundation | Adapter interface, Gemini implementation, env settings, timeout/circuit handling | 1-2 days |
| Explanation integration | Move existing Claude logic behind interface, provider-neutral validation, tests | 1-2 days |
| Staff questions | Context payload, strict schema, deterministic fallback, UI/tests | 1-2 days |
| OCR interpretation | Candidate-only Pydantic schema, raw OCR preservation, rerun deterministic normalizer, UI confirmation | 3-5 days |
| Recipe assistance | Endpoint, authorization, suggestion preview, deterministic verification, UI | 3-5 days |
| Groq/Ollama adapters | Provider implementations and live smoke tests | 1-2 days |
| Safety regression | Provider outages, invalid JSON, unsupported claims, omission tests | 2-3 days |

**Realistic first release:** 5-8 engineering days for provider-neutral explanation and contextual staff questions, with Groq/Ollama optional adapters. OCR interpretation requires a separate 3-5 day phase.

## 12. Final recommendation

### Implement first

1. Centralize the LLM client in `backend/app/core/llm.py`.
2. Add Gemini free-tier support.
3. Improve the existing explanation integration:
   - exact structured assessment payload
   - Pydantic response
   - strict outcome/allergen/conflict validation
   - deterministic fallback
4. Optionally add contextual staff questions using only known dish/evidence context.
5. Preserve existing Claude integrations behind provider adapters, not as a safety dependency.

### Implement cautiously

- OCR interpretation can fit but should be a confirmation workflow. It must never bypass normalization or write verified evidence.
- Restaurant recipe assistance can fit if all output remains a draft and staff confirmation is explicit.

### Do not implement

- LLM final classification.
- LLM conversion of UNKNOWN to NOT LISTED.
- LLM absence decisions.
- LLM evidence reliability or source-verification decisions.
- LLM conflict detection/reconciliation.
- Automatic OCR correction into evidence.
- LLM-generated staff answers or recipe facts.
- Provider-generated "safe/allergen-free" claims.

## Final answer

**Can we integrate a useful LLM layer into the existing AllergyGuard project using a genuinely free API, without disrupting the current implementation or weakening allergen safety?**

**Yes.** The safest and most practical plan is to use the Gemini Developer API free tier for one low-cost presentation/interpretation role, with Ollama available for private/offline demos and deterministic fallbacks for every provider failure. Groq is a strong fallback candidate for speed and strict JSON if its exact account-specific free allowance is verified before deployment.

Implement explanation rewriting first. Keep all classification, evidence, source reliability, conflict detection, outcomes and warnings under `assess()` and the existing knowledge base. Add OCR and recipe assistance only as unverified suggestions that require deterministic processing and human confirmation.
