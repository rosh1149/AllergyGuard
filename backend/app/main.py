import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.routes import (
    account,
    admin,
    allergens,
    analyze,
    auth,
    community,
    community_sharing,
    feedback,
    history,
    indian_platform,
    ingredient_images,
    knowledge,
    packaged,
    profile,
    public,
    restaurant_analysis,
    restaurants,
    review,
    reviewer,
)
from app.core import background
from app.core.config import get_settings
from app.core.observability import RequestContextMiddleware
from app.db.init_db import init_db
from app.db.session import engine

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield
    background.shutdown()


settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(RequestContextMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API = "/api"
app.include_router(auth.router, prefix=API)
app.include_router(profile.router, prefix=API)
app.include_router(allergens.router, prefix=API)
app.include_router(restaurants.router, prefix=API)
app.include_router(analyze.router, prefix=API)
app.include_router(packaged.router, prefix=API)
app.include_router(restaurant_analysis.router, prefix=API)
app.include_router(public.router, prefix=API)
app.include_router(feedback.router, prefix=API)
app.include_router(knowledge.router, prefix=API)
app.include_router(history.router, prefix=API)
app.include_router(review.admin_router, prefix=API)
app.include_router(review.restaurant_router, prefix=API)
app.include_router(review.sources_router, prefix=API)
app.include_router(admin.router, prefix=API)
app.include_router(account.router, prefix=API)
app.include_router(indian_platform.router, prefix=API)
app.include_router(community.router, prefix=API)
app.include_router(community_sharing.router, prefix=API)
app.include_router(reviewer.router, prefix=API)
app.include_router(ingredient_images.router, prefix=API)


@app.get(f"{API}/health", tags=["health"])
def health() -> dict:
    from app.core.redis_state import redis_health_check

    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "database": "ok",
        "redis": redis_health_check(),
        "demo_mode": bool(settings.seed_demo_data and settings.environment != "production"),
    }
