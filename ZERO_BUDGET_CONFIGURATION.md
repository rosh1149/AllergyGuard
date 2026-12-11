# AllergyGuard Zero-Budget Configuration Guide

## 1. Local Full Zero-Budget Stack (Docker Compose)
Start PostgreSQL, Backend, Frontend, and self-hosted SearXNG (`http://localhost:8888`) with ₹0 cost:
```powershell
docker compose --profile searxng up -d
```
Optional profiles (also ₹0):
- Shared state across multiple backend workers: `docker compose --profile redis up -d` (`REDIS_URL=redis://redis:6379/0`)
- Optional local CPU/GPU vision server (slow on CPU-only): `docker compose --profile local-vision up -d`

## 2. Environment Variables (`.env`)
```ini
# Self-hosted SearXNG (no API key needed)
WEB_SEARCH_ENABLED=true
WEB_SEARCH_PROVIDER=searxng
SEARXNG_BASE_URL=http://localhost:8888   # use http://searxng:8080 inside Docker backend
WEB_SEARCH_TIMEOUT=8
WEB_SEARCH_MAX_RESULTS=8

# Strict free-only OpenRouter (optional; deterministic fallback works with empty key)
LLM_PROVIDER=openrouter
OPENROUTER_ENABLED=true
OPENROUTER_API_KEY=
OPENROUTER_MODEL=openrouter/free
OPENROUTER_FREE_ONLY=true
OPENROUTER_DAILY_LIMIT=45
```

## 3. Cloud Free-Tier Configuration (`render.yaml`)
Render's free web-service plan runs a single container (`allergyguard-api`) + `allergyguard-db`. `render.yaml` sets `WEB_SEARCH_ENABLED=false` and `WEB_SEARCH_PROVIDER=disabled` so cloud deployments operate cleanly at ₹0 using Open Food Facts + approved manufacturer domains + OpenRouter free + deterministic engine.
