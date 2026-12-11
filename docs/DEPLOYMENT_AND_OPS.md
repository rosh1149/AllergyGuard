# Production Deployment, Backup & Operations Guide

## 1. Production Environment Validation
- `ENVIRONMENT=production` enforces a non-default `JWT_SECRET` (startup fails if `JWT_SECRET` equals the dev default).
- Set `SEED_DEMO_DATA=false` and `BACKGROUND_INLINE=false` in production.
- Configure `CORS_ORIGINS` to your exact frontend origin(s) (e.g. `https://allergyguard.vercel.app`).
- Set `TRUSTED_PROXY_IPS` only to your reverse proxy / load balancer IPs so `X-Forwarded-For` cannot be spoofed for rate limiting or login throttling.

## 2. Optional Redis Shared State (Multi-Worker)
For multi-worker Uvicorn/Gunicorn deployments, enable Redis so rate limits, failed-login lockouts, and shared caches operate consistently across workers:
```bash
# Local Docker Compose with Redis:
docker compose --profile redis up -d

# Environment variables:
REDIS_URL=redis://redis:6379/0
REDIS_KEY_PREFIX=ag:
```
Check readiness via `GET /api/health` (`"redis": {"configured": true, "status": "ok"}`).

## 3. Database Migrations, Backup & Rollback
```bash
# Run migrations (inside backend/ or backend container):
alembic upgrade head

# Backup PostgreSQL before schema changes:
pg_dump -U allergyguard -Fc allergyguard > backup_$(date +%Y%m%d_%H%M%S).dump

# Restore from backup:
pg_restore -U allergyguard -d allergyguard --clean --if-exists backup_YYYYMMDD_HHMMSS.dump

# Rollback one Alembic revision if needed:
alembic downgrade -1
```

## 4. Isolated Test Environment
```powershell
# Start isolated ephemeral Postgres 16 (port 5434) and run full suite with Tesseract 5.5.0:
docker compose -f docker-compose.test.yml up -d test-db
docker compose -f docker-compose.test.yml run --rm test-runner python -m pytest -q
```
