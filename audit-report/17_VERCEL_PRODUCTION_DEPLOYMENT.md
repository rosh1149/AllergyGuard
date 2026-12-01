# 17 — AllergyGuard Production Deployment Report (Vercel + Persistent Backend)

## 1. Deployment Architecture & Vercel Backend Compatibility Analysis

| Component | Target Platform | Rationale |
|---|---|---|
| **Frontend (React 19 + TypeScript + Vite)** | **Vercel** (`frontend/` root directory) | Static SPA built with `npm run build` → `dist/`, served globally over HTTPS with `frontend/vercel.json` SPA rewrites for React Router deep links. |
| **Backend (FastAPI + Python 3.12)** | **Persistent Docker Hosting (Render / Railway / Fly.io)** via `backend/Dockerfile` | **Incompatible with Vercel Python Functions:** (1) `app/packaged/ocr.py` shells out to the `tesseract-ocr` native binary (`apt-get install tesseract-ocr tesseract-ocr-eng`), which is absent in Vercel serverless Python; (2) Vercel's 4.5 MB request body limit blocks multi-photo uploads (up to 3 × 10 MB = 30 MB); (3) `app/core/background.py` uses an in-process `ThreadPoolExecutor` and `app/db/init_db.py` runs Alembic migrations + seeding on `lifespan` startup. |
| **Database (PostgreSQL 16)** | **Managed PostgreSQL 16** (Render Postgres / Neon / Supabase) | Persistent relational storage for 29 tables across Alembic revisions `0001`–`0004`. |

## 2. Configuration Prepared in Repository
1. **`frontend/vercel.json`:** Added SPA catch-all rewrite (`/(.*)` → `/index.html`) so direct navigation and refreshes on `/login`, `/signup`, `/check/packaged`, `/check/restaurant`, `/history`, `/explore/ingredients`, `/passport`, `/passport/shared/:token`, `/admin`, and `/dashboard` resolve cleanly.
2. **`frontend/src/api/client.ts`:** Added `VITE_API_BASE_URL` support (`const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");`). When unset locally, requests continue to use relative `/api/...` through Vite/Nginx proxies; in production on Vercel, requests route to `https://<backend-host>/api/...`.
3. **`backend/Dockerfile`:** Updated `CMD` to bind `${PORT:-8000}` for PaaS compatibility (Render, Railway, Fly.io).
4. **`render.yaml`:** Added Blueprint definition for `allergyguard-db` (PostgreSQL 16) + `allergyguard-api` (Dockerized FastAPI with `/api/health` check, auto-generated `JWT_SECRET`, and `ENVIRONMENT=production`).

## 3. Environment Variables Checklist (Names Only — No Secrets)

### Vercel (`frontend` project: `allergyguard`)
| Variable | Purpose |
|---|---|
| `VITE_API_BASE_URL` | Public HTTPS URL of the deployed FastAPI backend (e.g., `https://allergyguard-api.onrender.com`) — no trailing slash, no `localhost` |

### Backend (`allergyguard-api`)
| Variable | Purpose |
|---|---|
| `ENVIRONMENT` | Set to `production` (enforces non-default `JWT_SECRET`) |
| `DATABASE_URL` | Managed PostgreSQL 16 connection string (`postgresql+psycopg://...`) |
| `JWT_SECRET` | Cryptographically random 32+ byte secret |
| `JWT_EXPIRE_MINUTES` | Token lifetime (default `1440`) |
| `CORS_ORIGINS` | Exact Vercel production origin(s) (e.g., `https://allergyguard.vercel.app`) |
| `SEED_DEMO_DATA` | `false` in production (create admin via `python -m app.cli create-admin`) |
| `ANTHROPIC_API_KEY` | Optional — enables Claude explanations, vision ID, and public recipe search (falls back to deterministic templates if empty) |
| `WEB_SEARCH_PROVIDER` / `WEB_SEARCH_API_KEY` | Optional — enables Brave web search (`brave`) |

## 4. Current Deployment Status & Blockers
- **Frontend Production Build:** Verified locally (`tsc -b && vite build` passes cleanly).
- **Live Cloud Deployment Status:** **BLOCKED on Provider Authentication**:
  - `npx vercel whoami` returned `Logged out` (no Vercel CLI session or token present in `%USERPROFILE%\.vercel` or `%APPDATA%\com.vercel.cli`).
  - No `render`, `railway`, or `flyctl` CLI is installed or authenticated on this machine, and uncommitted local changes have not been pushed to GitHub.

## 5. Exact Steps to Complete Live Deployment
1. **Commit & Push Changes to GitHub** (`rosh1149/AllergyGuard`) so Vercel and Render/Railway can build from `main` (without committing `.env`).
2. **Deploy Backend + Managed PostgreSQL:**
   - Connect `rosh1149/AllergyGuard` on **Render** (Blueprint via `render.yaml`) or **Railway**, provision PostgreSQL 16 + `backend/Dockerfile`, and copy the live `https://...onrender.com` URL.
   - Verify `GET https://<backend-url>/api/health` returns `{"status":"ok","database":"ok"}`.
3. **Authenticate & Deploy Frontend on Vercel:**
   - Run `npx vercel login` in terminal and complete browser OAuth.
   - From `frontend/`, run `npx vercel link --project allergyguard`, set `VITE_API_BASE_URL` in Vercel Project Settings → Environment Variables (Production), and run `npx vercel --prod`.
4. **Update Backend `CORS_ORIGINS`:** Set `CORS_ORIGINS` to the exact deployed Vercel URL (`https://allergyguard.vercel.app` or assigned `.vercel.app` domain).
