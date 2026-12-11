from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request, UploadFile, status

from app.api.deps import DB, CurrentCustomer
from app.core.cache import MISSING, TTLCache
from app.core.config import get_settings
from app.core.rate_limit import enforce_rate_limit
from app.packaged.images import ImageError, load_image
from app.packaged.off import OFF_CACHE, OpenFoodFactsClient
from app.packaged.pipeline import PackagedAnalysisOut, run_packaged_pipeline_async

router = APIRouter(prefix="/analyze", tags=["analysis"])

MAX_IMAGES = 3
_IDEMPOTENCY_CACHE = TTLCache("packaged_idempotency", max_items=500)


_SHARED_WEB_CLIENT: httpx.Client | None = None


def get_off_client() -> OpenFoodFactsClient | None:
    return OpenFoodFactsClient(cache=OFF_CACHE)


def get_web_client() -> httpx.Client | None:
    """Pooled HTTP client for manufacturer pages and web search (None disables both)."""
    global _SHARED_WEB_CLIENT
    if _SHARED_WEB_CLIENT is None or _SHARED_WEB_CLIENT.is_closed:
        _SHARED_WEB_CLIENT = httpx.Client(
            headers={"User-Agent": get_settings().off_user_agent},
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
        )
    return _SHARED_WEB_CLIENT


def load_uploads(images: list[UploadFile]) -> list:
    if len(images) > MAX_IMAGES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Upload at most {MAX_IMAGES} photos.")
    s = get_settings()
    max_bytes = s.max_upload_mb * 1024 * 1024
    max_total_bytes = s.max_total_upload_mb * 1024 * 1024
    total_bytes = 0
    loaded = []
    for i, f in enumerate(images, 1):
        data = f.file.read(max_bytes + 1)
        total_bytes += len(data)
        if total_bytes > max_total_bytes:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                f"Total upload size exceeds {s.max_total_upload_mb} MB.",
            )
        try:
            loaded.append(load_image(data, max_bytes, index=i - 1))
        except ImageError as e:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Photo {i}: {e}")
    return loaded


@router.post("/packaged", response_model=PackagedAnalysisOut)
async def analyze_packaged(
    request: Request,
    user: CurrentCustomer,
    db: DB,
    off: Annotated[OpenFoodFactsClient | None, Depends(get_off_client)],
    web: Annotated[httpx.Client | None, Depends(get_web_client)],
    images: Annotated[list[UploadFile] | None, File(description="1-3 photos: front of pack and/or ingredient label")] = None,
    barcode: Annotated[str, Form(max_length=20)] = "",
    product_name: Annotated[str, Form(max_length=200)] = "",
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> PackagedAnalysisOut:
    """Analyze a packaged food from photos (and/or a typed barcode) against the customer's allergies."""
    images = [f for f in images or [] if f.filename]
    s = get_settings()
    enforce_rate_limit(
        request,
        user_id=user.id,
        bucket="analyze_packaged_heavy" if images else "analyze_packaged",
        limit=s.rate_limit_heavy_per_minute if images else s.rate_limit_analysis_per_minute,
    )
    if idempotency_key:
        ikey = f"idem:{user.id}:{idempotency_key.strip()}"
        from app.core.redis_state import redis_cache_get

        rcached = redis_cache_get(ikey)
        if isinstance(rcached, dict):
            return PackagedAnalysisOut.model_validate(rcached)
        cached = _IDEMPOTENCY_CACHE.get((user.id, idempotency_key.strip()))
        if cached is not MISSING:
            return cached

    if not images and not barcode.strip() and not product_name.strip():
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Upload at least one photo, or enter a barcode or product name."
        )
    loaded = load_uploads(images)
    out = await run_packaged_pipeline_async(db, user, loaded, barcode=barcode, product_name=product_name, off=off, web=web)
    if idempotency_key:
        from app.core.redis_state import redis_cache_set

        _IDEMPOTENCY_CACHE.set((user.id, idempotency_key.strip()), out, ttl_seconds=300)
        redis_cache_set(f"idem:{user.id}:{idempotency_key.strip()}", out.model_dump(mode="json"), ttl_seconds=300)
    return out
