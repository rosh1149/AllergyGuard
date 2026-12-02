"""Automatic Ingredient Image Discovery Service with caching, relevance scoring, and fallback."""

from __future__ import annotations

import logging
import re
import threading
import time
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.background import submit
from app.core.config import get_settings
from app.images.providers import PROVIDERS, ImageCandidate, IngredientImageProvider, is_compatible_license
from app.images.security import ImageSecurityError, download_and_validate_image
from app.images.stickers import infer_fallback_category
from app.models import Allergen, ConceptAlias, IngredientConcept, IngredientImage, IngredientImageStatus
from app.models.common import utcnow

log = logging.getLogger(__name__)

_CANONICAL_ALIASES: dict[str, tuple[str, list[str]]] = {
    "peanut": ("peanut", ["peanuts", "groundnut"]),
    "peanuts": ("peanut", ["peanut", "groundnut"]),
    "groundnut": ("peanut", ["peanut", "peanuts"]),
    "groundnuts": ("peanut", ["peanut", "peanuts"]),
    "bengal gram": ("chickpea", ["chickpeas", "chana"]),
    "chickpea": ("chickpea", ["chickpeas", "bengal gram"]),
    "kiwi fruit": ("kiwi", ["kiwi", "kiwifruit"]),
    "kiwi": ("kiwi", ["kiwi fruit", "kiwifruit"]),
    "casein": ("casein", ["milk protein", "sodium caseinate"]),
    "soya": ("soy", ["soybean", "soybeans"]),
    "soybeans": ("soy", ["soy", "soybean"]),
    "tree_nuts": ("tree nuts", ["almonds", "walnuts", "cashews"]),
}

_AVOID_KEYWORDS = ("watermark", "shutterstock", "alamy", "getty", "istock", "logo", "collage", "infographic", "diagram", "chart")

_inflight_locks: dict[str, threading.Lock] = {}
_inflight_guard = threading.Lock()


def _lock_for(norm_name: str) -> threading.Lock:
    with _inflight_guard:
        if norm_name not in _inflight_locks:
            _inflight_locks[norm_name] = threading.Lock()
        return _inflight_locks[norm_name]


def normalize_ingredient_name(
    raw: str, db: Session | None = None
) -> tuple[str, list[str], int | None, int | None]:
    cleaned = re.sub(r"\s+", " ", (raw or "").strip().lower())
    if not cleaned:
        return "", [], None, None

    canonical, aliases = _CANONICAL_ALIASES.get(cleaned, (cleaned, [cleaned]))
    concept_id: int | None = None
    allergen_id: int | None = None

    if db is not None:
        al = db.scalar(select(Allergen).where((Allergen.code == cleaned) | (Allergen.name.ilike(cleaned))))
        if al is not None:
            allergen_id = al.id
        ca = db.scalar(select(ConceptAlias).where(ConceptAlias.alias == cleaned))
        if ca is not None:
            concept_id = ca.concept_id
            concept = db.get(IngredientConcept, ca.concept_id)
            if concept:
                canonical = concept.name.lower()
                if canonical not in aliases:
                    aliases = [canonical] + aliases
        else:
            concept = db.scalar(select(IngredientConcept).where(IngredientConcept.slug == cleaned))
            if concept is not None:
                concept_id = concept.id
                canonical = concept.name.lower()

    queries = list(dict.fromkeys([f"{canonical} illustration", f"{canonical} food", canonical]))
    return canonical, queries, concept_id, allergen_id


def evaluate_relevance(cand: ImageCandidate, canonical: str, aliases: list[str]) -> float:
    """Score candidate 0-100. Returns -1.0 if license is incompatible."""
    if not is_compatible_license(cand.license_name):
        return -1.0

    text = f"{cand.title} {cand.description}".lower()
    if any(bad in text for bad in _AVOID_KEYWORDS):
        return 0.0

    score = 0.0
    # 1. Ingredient name match (35)
    if canonical in cand.title.lower():
        score += 35.0
    elif canonical in text:
        score += 22.0

    # 2. Alternative-name match (20)
    if any(a.lower() in text for a in aliases if a.lower() != canonical):
        score += 20.0
    elif canonical in text:
        score += 10.0

    # 3. Description relevance (15)
    if any(w in text for w in ("food", "ingredient", "fruit", "seed", "nut", "grain", "dairy", "botanical")):
        score += 15.0

    # 4. Visual suitability (15)
    if cand.image_type == "illustration":
        score += 15.0
    else:
        score += 10.0

    # 5. Image quality & squareness (10)
    if cand.width >= 200 and cand.height >= 200:
        ratio = min(cand.width, cand.height) / max(cand.width, cand.height)
        score += 10.0 if ratio >= 0.65 else 6.0
    elif cand.width == 0:
        score += 5.0

    # 6. Licensing clarity (5)
    if cand.license_url or cand.attribution:
        score += 5.0

    return round(score, 2)


class IngredientImageDiscoveryService:
    def __init__(self, providers: dict[str, IngredientImageProvider] | None = None) -> None:
        self.providers = providers or PROVIDERS

    def get_cached(self, db: Session, raw_name: str) -> IngredientImage | None:
        canonical, _, _, _ = normalize_ingredient_name(raw_name, db)
        if not canonical:
            return None
        return db.scalar(
            select(IngredientImage).where(
                IngredientImage.normalized_name == canonical,
                IngredientImage.is_primary.is_(True),
            )
        )

    def discover_sync(self, db: Session, raw_name: str, *, force: bool = False) -> IngredientImage | None:
        settings = get_settings()
        canonical, queries, concept_id, allergen_id = normalize_ingredient_name(raw_name, db)
        if not canonical:
            return None

        lock = _lock_for(canonical)
        with lock:
            existing = self.get_cached(db, canonical)
            if existing is not None and not force:
                if existing.verification_status in (
                    IngredientImageStatus.VALIDATED.value,
                    IngredientImageStatus.APPROVED.value,
                    IngredientImageStatus.FALLBACK.value,
                ):
                    return existing

            category = infer_fallback_category(canonical)
            if not settings.image_discovery_enabled:
                return self._save_fallback(db, existing, canonical, raw_name, concept_id, allergen_id, category, "Image discovery disabled.")

            provider_names = [p.strip() for p in settings.image_provider_priority.split(",") if p.strip()]
            storage_dir = Path(settings.image_storage_dir)
            max_bytes = settings.image_max_download_size_mb * 1024 * 1024
            last_error = ""

            best_cand: ImageCandidate | None = None
            best_score = -1.0

            for pname in provider_names:
                prov = self.providers.get(pname)
                if prov is None:
                    continue
                for q in queries[:2]:
                    for attempt in range(2):
                        try:
                            cands = prov.search(q, timeout=settings.image_discovery_timeout)
                            for c in cands:
                                sc = evaluate_relevance(c, canonical, queries)
                                if sc > best_score:
                                    best_score = sc
                                    best_cand = c
                            break
                        except Exception as exc:
                            last_error = f"{pname}: {exc}"
                            log.warning("Image provider %s error for '%s' (attempt %d): %s", pname, q, attempt + 1, exc)
                            if attempt == 0:
                                time.sleep(0.25)
                    if best_score >= 60.0:
                        break
                if best_score >= 60.0:
                    break

            if best_cand is not None and best_score >= 45.0:
                try:
                    validated = download_and_validate_image(
                        best_cand.image_url,
                        storage_dir=storage_dir,
                        timeout=settings.image_discovery_timeout,
                        max_bytes=max_bytes,
                    )
                    return self._save_validated(
                        db,
                        existing,
                        canonical=canonical,
                        display_name=raw_name.strip(),
                        concept_id=concept_id,
                        allergen_id=allergen_id,
                        cand=best_cand,
                        score=best_score,
                        filename=validated.filename,
                        mime_type=validated.mime_type,
                        width=validated.width,
                        height=validated.height,
                        category=category,
                    )
                except ImageSecurityError as exc:
                    last_error = str(exc)
                    log.warning("Image validation failed for '%s': %s", canonical, exc)

            return self._save_fallback(
                db,
                existing,
                canonical,
                raw_name.strip(),
                concept_id,
                allergen_id,
                category,
                last_error or "No eligible licensed image found.",
            )

    def _save_validated(
        self,
        db: Session,
        existing: IngredientImage | None,
        *,
        canonical: str,
        display_name: str,
        concept_id: int | None,
        allergen_id: int | None,
        cand: ImageCandidate,
        score: float,
        filename: str,
        mime_type: str,
        width: int,
        height: int,
        category: str,
    ) -> IngredientImage:
        if existing is not None:
            existing.is_primary = False
        rec = IngredientImage(
            normalized_name=canonical,
            display_name=display_name or canonical,
            concept_id=concept_id,
            allergen_id=allergen_id,
            provider=cand.provider,
            source_url=cand.image_url,
            source_page_url=cand.source_page_url,
            image_title=cand.title[:300],
            creator=cand.creator[:200],
            license_name=cand.license_name[:100],
            license_url=cand.license_url,
            license_version=cand.license_version[:40],
            attribution=cand.attribution,
            storage_path=filename,
            mime_type=mime_type,
            width=width,
            height=height,
            image_type=cand.image_type,
            fallback_category=category,
            relevance_score=score,
            verification_status=IngredientImageStatus.VALIDATED.value,
            is_primary=True,
            is_fallback=False,
            last_verified_at=utcnow(),
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return rec

    def _save_fallback(
        self,
        db: Session,
        existing: IngredientImage | None,
        canonical: str,
        display_name: str,
        concept_id: int | None,
        allergen_id: int | None,
        category: str,
        error_message: str,
    ) -> IngredientImage:
        if existing is not None:
            existing.is_primary = False
        rec = IngredientImage(
            normalized_name=canonical,
            display_name=display_name or canonical,
            concept_id=concept_id,
            allergen_id=allergen_id,
            provider="fallback",
            image_title=f"{display_name or canonical} ({category} fallback)",
            license_name="AllergyGuard Botanical Fallback",
            attribution="AllergyGuard internal botanical sticker",
            mime_type="image/svg+xml",
            width=128,
            height=128,
            image_type="fallback_sticker",
            fallback_category=category,
            relevance_score=0.0,
            verification_status=IngredientImageStatus.FALLBACK.value,
            is_primary=True,
            is_fallback=True,
            error_message=error_message[:500],
            last_verified_at=utcnow(),
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return rec


discovery_service = IngredientImageDiscoveryService()


def enqueue_discovery(raw_name: str) -> None:
    """Trigger background image discovery without blocking the user request."""
    submit(f"image_discovery:{raw_name[:40]}", lambda db: discovery_service.discover_sync(db, raw_name))
