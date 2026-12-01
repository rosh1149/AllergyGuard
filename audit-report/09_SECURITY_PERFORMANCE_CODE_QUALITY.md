# 09 — Security, Performance & Code Quality Audit

## 1. Security Audit

| ID | Area | Finding & Evidence | Severity | Status / Mitigation |
|---|---|---|---|---|
| **SEC-01** | **Unauthenticated Endpoint vs Docs** | `GET /api/knowledge/decision-matrix` (`backend/app/api/routes/knowledge.py:45-46`) requires `CurrentUser`, returning `401` when unauthenticated, contradicting `SECURITY.md` ("What works without signing in... the published decision matrix"). | **Low** | Align implementation (`knowledge.py` remove `CurrentUser`) or update `SECURITY.md`. |
| **SEC-02** | **In-Process Throttling & Limits** | `throttle.py` (login lockout) and `limits.py` (image job semaphore) and `sources/base.py` (circuit breakers) are stored in Python process memory (`_failures`, `_slots`, `_breakers`). Multi-worker uvicorn or multi-replica deployments will not share state. | **Medium** | Documented in `SECURITY.md` & `LIMITATIONS.md`; use Redis for multi-worker production. |
| **SEC-03** | **No Server-Side Token Revocation** | `create_access_token` (`security.py:20-29`) issues stateless HS256 JWTs (`exp` 24h, `sub`, `role`, `iat`). Password changes or sign-out do not invalidate active tokens before expiry. | **Low** | Add token version / `jti` blocklist if immediate revocation is required. |
| **SEC-04** | **Analysis Endpoint Rate Limiting** | No application-level rate limiting on `/api/analyze/*` or `/api/auth/register/*`; `nginx.conf` has `client_max_body_size 32m` but no `limit_req`. | **Medium** | Add reverse-proxy `limit_req` or FastAPI rate limiter before public exposure. |
| **SEC-05** | **Tenant Isolation & Role Boundaries** | `RestaurantAccess` (`deps.py:60-84`) checks membership before any dashboard logic and returns `404` for non-members. Role boundaries (`ANY_MEMBER`, `EDITORS`, `OWNERS`, `CurrentCustomer`, `CurrentAdmin`) verified live (`403` on cross-role access). | **PASS** | Automated OpenAPI sweep in `test_step_e.py` & `test_security.py`. |
| **SEC-06** | **Upload Abuse & Decompression Bombs** | `packaged/images.py:49-65` enforces `MAX_UPLOAD_MB` (10 MB), max 3 files, `MAX_PIXELS=60_000_000` *before* decode, `Image.verify()`, and `ALLOWED_FORMATS={"JPEG","PNG","WEBP"}`. | **PASS** | Photos processed in memory and never persisted. |
| **SEC-07** | **PII-Free Logging & Security Headers** | `observability.py` injects `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, and `Cache-Control: no-store` on `/api/*`. | **PASS** | Verified in `test_security.py::test_logs_contain_no_personal_data`. |
| **SEC-08** | **SSRF Consideration (Web / Manufacturer)** | `ManufacturerPageAdapter` only fetches admin-approved domains; `WebSearchAdapter` fetches Brave URLs (`http`/`https` check). No private-IP/link-local blocklist on `fetch_page()` (`sources/web.py:98`). | **Low** | Add private/loopback IP check before `client.get(url)` if untrusted URLs can ever reach `fetch_page`. |

## 2. Performance & Reliability Audit
- **Live Measured Timings (2026-12-01 on Docker stack):**
  - `GET /api/health`: `90 ms`
  - `POST /api/auth/login`: `289 ms` (bcrypt cost)
  - `POST /api/analyze/text`: `38–94 ms` end-to-end (including auth, DB assessment write, normalization, and template explanation)
  - `POST /api/analyze/packaged` (invalid barcode): `5 ms` engine duration
- **Engine & Concurrency (`docs/PERFORMANCE.md`):**
  - `OMP_THREAD_LIMIT=1` in `app/packaged/ocr.py:21` prevents Tesseract OpenMP thread contention across concurrent photo jobs.
  - `BoundedSemaphore` (`max_concurrent_image_jobs=0` → CPU core count) caps concurrent OCR jobs and returns `503 Retry-After: 10` on timeout (`image_job_wait_seconds=30`).
  - `OFF_CACHE` caches Open Food Facts hits (6h), not-found (10m), and searches (1h), never failures, with `product_snapshots` DB fallback when OFF is down.
  - `knowledge_base` and `normalize_ingredients` results are cached per `knowledge_version`.

## 3. Code Quality & Portability Audit
- **Zero `TODO`/`FIXME`/`HACK`/`STUB` markers** found across `backend/app/` and `frontend/src/`.
- **Platform Portability Defect (`CQ-01`, Medium):** `backend/app/core/limits.py:13` unconditionally executes `import resource`, which is a POSIX-only stdlib module. Running the backend natively on Windows without Docker raises `ModuleNotFoundError: No module named 'resource'`. (Works cleanly in Linux Docker container.)
- **Clean Separation of Concerns:** Pipelines (`packaged/`, `restaurant/`) only gather `EvidenceSource` objects; all normalization, ontology traversal, fusion, and `R1–R6` rules live in `engine/`.
- **Docker & Deployment:** `docker-compose.yml` defines `db` (`postgres:16-alpine` with `pg_isready` healthcheck), `backend` (`python:3.12-slim` + `tesseract-ocr`), and `frontend` (`nginx:1.27-alpine` proxying `/api/` with `client_max_body_size 32m` and `proxy_read_timeout 180s`). Note: `backend/.dockerignore` excludes `tests/`, keeping the runtime image lean (though `pytest` cannot be run inside the container without mounting `tests/`).
