"""Ingredient image lookup, batch retrieval, cached file serving, and admin management."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, File, HTTPException, Query, Response, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DB, CurrentAdmin
from app.community.service import write_audit_log
from app.core.config import get_settings
from app.images.discovery import discovery_service, enqueue_discovery, normalize_ingredient_name
from app.images.security import ImageSecurityError, validate_and_reencode_bytes
from app.images.stickers import infer_fallback_category, render_fallback_svg
from app.models import IngredientImage, IngredientImageStatus
from app.models.common import utcnow

router = APIRouter(tags=["ingredient-images"])


def _image_out(rec: IngredientImage | None, raw_name: str) -> dict[str, Any]:
    if rec is None:
        cat = infer_fallback_category(raw_name)
        return {
            "id": None,
            "normalized_name": raw_name.strip().lower(),
            "display_name": raw_name.strip(),
            "image_url": f"/api/ingredient-images/fallback/{cat}?label={raw_name.strip()}",
            "fallback_url": f"/api/ingredient-images/fallback/{cat}",
            "fallback_category": cat,
            "provider": "fallback",
            "license_name": "AllergyGuard Botanical Fallback",
            "license_url": "",
            "attribution": "AllergyGuard internal botanical sticker",
            "source_page_url": "",
            "creator": "",
            "verification_status": IngredientImageStatus.FALLBACK.value,
            "is_fallback": True,
            "width": 128,
            "height": 128,
        }
    v_param = int(rec.updated_at.timestamp()) if rec.updated_at else 1
    url = (
        f"/api/ingredient-images/fallback/{rec.fallback_category}?label={rec.display_name or rec.normalized_name}"
        if rec.is_fallback or not rec.storage_path
        else f"/api/ingredient-images/file/{rec.id}?v={v_param}"
    )
    return {
        "id": rec.id,
        "normalized_name": rec.normalized_name,
        "display_name": rec.display_name,
        "image_url": url,
        "fallback_url": f"/api/ingredient-images/fallback/{rec.fallback_category}",
        "fallback_category": rec.fallback_category,
        "provider": rec.provider,
        "license_name": rec.license_name,
        "license_url": rec.license_url,
        "attribution": rec.attribution,
        "source_page_url": rec.source_page_url,
        "creator": rec.creator,
        "verification_status": rec.verification_status,
        "is_fallback": rec.is_fallback,
        "width": rec.width,
        "height": rec.height,
        "relevance_score": rec.relevance_score,
    }


@router.get("/ingredient-images/fallback/{category}")
def get_fallback_sticker(category: str, label: str = "") -> Response:
    svg = render_fallback_svg(category, label)
    return Response(
        content=svg,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.get("/ingredient-images/file/{image_id}")
def get_cached_image_file(image_id: int, db: DB) -> Response:
    rec = db.get(IngredientImage, image_id)
    if rec is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found.")
    if rec.is_fallback or not rec.storage_path:
        svg = render_fallback_svg(rec.fallback_category, rec.display_name or rec.normalized_name)
        return Response(content=svg, media_type="image/svg+xml")

    storage_dir = Path(get_settings().image_storage_dir).resolve()
    target = (storage_dir / rec.storage_path).resolve()
    if target.parent != storage_dir or not target.exists():
        svg = render_fallback_svg(rec.fallback_category, rec.display_name or rec.normalized_name)
        return Response(content=svg, media_type="image/svg+xml")

    return Response(
        content=target.read_bytes(),
        media_type=rec.mime_type or "image/webp",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.get("/ingredient-images/lookup")
def lookup_ingredient_image(
    db: DB,
    name: str = Query(min_length=1, max_length=200),
    discover: bool = True,
) -> dict[str, Any]:
    rec = discovery_service.get_cached(db, name)
    if rec is None and discover and get_settings().image_discovery_enabled:
        enqueue_discovery(name)
    return _image_out(rec, name)


class BatchLookupIn(BaseModel):
    names: list[str] = Field(min_length=1, max_length=50)
    discover: bool = True


@router.post("/ingredient-images/batch")
def batch_lookup_images(data: BatchLookupIn, db: DB) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for raw in data.names:
        rec = discovery_service.get_cached(db, raw)
        if rec is None and data.discover and get_settings().image_discovery_enabled:
            enqueue_discovery(raw)
        out[raw] = _image_out(rec, raw)
    return {"images": out}


# ---------- Admin Management ----------


@router.get("/admin/ingredient-images")
def admin_list_ingredient_images(
    _: CurrentAdmin,
    db: DB,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 30,
) -> dict[str, Any]:
    rows = db.scalars(
        select(IngredientImage)
        .where(IngredientImage.is_primary.is_(True))
        .order_by(IngredientImage.updated_at.desc())
    ).all()
    start = (page - 1) * page_size
    return {
        "items": [_image_out(r, r.display_name or r.normalized_name) for r in rows[start : start + page_size]],
        "total": len(rows),
        "page": page,
        "page_size": page_size,
    }


@router.post("/admin/ingredient-images/rediscover")
def admin_rediscover_image(
    admin: CurrentAdmin,
    db: DB,
    name: str = Query(min_length=1, max_length=200),
) -> dict[str, Any]:
    rec = discovery_service.discover_sync(db, name, force=True)
    write_audit_log(
        db,
        actor=admin,
        action="admin_rediscover_ingredient_image",
        entity_type="ingredient_image",
        entity_id=rec.id if rec else None,
        reason=f"Triggered re-discovery for {name}",
        approval_status=rec.verification_status if rec else "",
    )
    db.commit()
    return _image_out(rec, name)


@router.post("/admin/ingredient-images/upload")
async def admin_upload_replacement_image(
    admin: CurrentAdmin,
    db: DB,
    name: str = Query(min_length=1, max_length=200),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    settings = get_settings()
    max_bytes = settings.image_max_download_size_mb * 1024 * 1024
    raw = await file.read()
    try:
        validated = validate_and_reencode_bytes(raw, max_bytes=max_bytes)
    except ImageSecurityError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    storage_dir = Path(settings.image_storage_dir)
    storage_dir.mkdir(parents=True, exist_ok=True)
    (storage_dir / validated.filename).write_bytes(validated.data)

    canonical, _, concept_id, allergen_id = normalize_ingredient_name(name, db)
    existing = discovery_service.get_cached(db, canonical)
    if existing is not None:
        existing.is_primary = False

    rec = IngredientImage(
        normalized_name=canonical,
        display_name=name.strip(),
        concept_id=concept_id,
        allergen_id=allergen_id,
        provider="admin_upload",
        image_title=f"{name.strip()} (admin uploaded)",
        creator=admin.full_name,
        license_name="Admin Approved Asset",
        attribution=f"Uploaded by {admin.full_name}",
        storage_path=validated.filename,
        mime_type=validated.mime_type,
        width=validated.width,
        height=validated.height,
        image_type="illustration",
        fallback_category=infer_fallback_category(canonical),
        relevance_score=100.0,
        verification_status=IngredientImageStatus.APPROVED.value,
        is_primary=True,
        is_fallback=False,
        last_verified_at=utcnow(),
    )
    db.add(rec)
    db.flush()
    write_audit_log(
        db,
        actor=admin,
        action="admin_upload_ingredient_image",
        entity_type="ingredient_image",
        entity_id=rec.id,
        reason=f"Admin replaced image for {canonical}",
        approval_status="APPROVED",
    )
    db.commit()
    db.refresh(rec)
    return _image_out(rec, name)


@router.delete("/admin/ingredient-images/{image_id}")
def admin_reject_image(image_id: int, admin: CurrentAdmin, db: DB) -> dict[str, Any]:
    rec = db.get(IngredientImage, image_id)
    if rec is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found.")
    rec.verification_status = IngredientImageStatus.REJECTED.value
    rec.is_primary = False
    fb = IngredientImage(
        normalized_name=rec.normalized_name,
        display_name=rec.display_name,
        concept_id=rec.concept_id,
        allergen_id=rec.allergen_id,
        provider="fallback",
        image_title=f"{rec.display_name or rec.normalized_name} fallback",
        license_name="AllergyGuard Botanical Fallback",
        attribution="AllergyGuard internal botanical sticker",
        mime_type="image/svg+xml",
        width=128,
        height=128,
        image_type="fallback_sticker",
        fallback_category=rec.fallback_category,
        verification_status=IngredientImageStatus.FALLBACK.value,
        is_primary=True,
        is_fallback=True,
        last_verified_at=utcnow(),
    )
    db.add(fb)
    write_audit_log(
        db,
        actor=admin,
        action="admin_reject_ingredient_image",
        entity_type="ingredient_image",
        entity_id=rec.id,
        reason=f"Rejected image for {rec.normalized_name}",
        approval_status="REJECTED",
    )
    db.commit()
    db.refresh(fb)
    return _image_out(fb, rec.normalized_name)
