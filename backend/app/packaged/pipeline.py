"""Packaged-food pipeline: photos -> parallel/progressive identification + multi-image OCR -> shared engine."""

from __future__ import annotations

import asyncio
import logging
from contextlib import nullcontext
from datetime import datetime

import httpx
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.limits import image_job
from app.core.timing import StageTimer
from app.engine.service import AssessmentLink, analyze_for_user
from app.engine.types import MIN_IDENTITY_CONFIDENCE, MIN_SOURCE_CONFIDENCE, AnalysisContext, EvidenceSource
from app.models import ManufacturerSite, ReviewKind, User
from app.models.common import utcnow
from app.packaged.identity import EvidenceAggregator, IdentityDecision, IdentityState
from app.packaged.images import LoadedImage
from app.packaged.off import OpenFoodFactsClient
from app.packaged.orchestrator import (
    AnalysisStateTracker,
    OrchestratedOutcome,
    ProcessingState,
    orchestrate_packaged_processing,
)
from app.packaged.snapshots import record_page, record_snapshot, saved_copy
from app.review.queue import ReviewFlag, queue_flags_later
from app.sources.open_food_facts import OpenFoodFactsAdapter
from app.sources.web import ManufacturerPageAdapter, ProductIdentity, WebSearchAdapter, search_provider

log = logging.getLogger(__name__)


class ProductInfo(BaseModel):
    barcode: str = ""
    name: str = ""
    brand: str = ""
    quantity: str = ""
    image_url: str = ""
    source_url: str = ""
    identification_method: str  # barcode | image_recognition | name_search | ocr_name_search
    identity_confidence: float
    confident: bool


class LabelInfo(BaseModel):
    ocr_available: bool
    ingredients_found: bool
    heading_found: bool
    ingredients_text: str = ""
    raw_text: str = ""
    confidence: float = 0.0
    from_image: int | None = None
    ai_interpretation: dict | None = None
    contains_declarations: list[str] = []
    may_contain_declarations: list[str] = []
    source_image_ids: list[str] = []


class ImageInfo(BaseModel):
    width: int
    height: int
    sharpness: float
    brightness: float
    issues: list[str]
    image_id: str = ""
    contrast: float = 0.0
    glare_ratio: float = 0.0
    quality_status: str = "good"
    is_duplicate: bool = False


class Step(BaseModel):
    name: str
    status: str  # done | skipped | failed
    detail: str = ""
    duration_ms: int | None = None


class ProductCandidate(BaseModel):
    barcode: str
    name: str
    similarity: float


class PackagedAnalysisOut(BaseModel):
    result: object
    product: ProductInfo | None
    label: LabelInfo
    images: list[ImageInfo]
    steps: list[Step]
    product_candidates: list[ProductCandidate] = []
    needs_confirmation: bool = False
    analysis_id: str = ""
    processing_state: str = ProcessingState.COMPLETED.value
    identity_state: str = IdentityState.UNIDENTIFIED.value
    alert_level: str = "SUCCESS"
    targeted_requests: list[str] = []
    vision_triggered: bool = False
    vision_reason: str = ""
    detected_products: list[str] = []
    ai_diagnostics: list[dict] = []


# Re-bind `result` annotation to AnalysisResult for FastAPI schema generation
PackagedAnalysisOut.model_fields["result"].annotation = __import__(
    "app.engine.types", fromlist=["AnalysisResult"]
).AnalysisResult
PackagedAnalysisOut.model_rebuild(force=True)


def _review_flags(
    ident: IdentityDecision,
    orch: OrchestratedOutcome,
    images: list[LoadedImage],
    identity_label: str,
) -> list[ReviewFlag]:
    """Uncertain input worth a person's look. Only text and scores are kept, never the photos."""
    flags: list[ReviewFlag] = []
    p = ident.product
    product_key = (p.barcode if p and ident.method == "barcode" else ident.query) or identity_label or "unidentified product"
    if ident.state == IdentityState.AMBIGUOUS:
        flags.append(
            ReviewFlag(
                ReviewKind.multiple_product_matches,
                ident.query or product_key,
                f"Several products match '{ident.query or product_key}'.",
                {"candidates": [c.model_dump() for c in ident.candidates]},
            )
        )
    elif p and ident.confidence < MIN_IDENTITY_CONFIDENCE:
        flags.append(
            ReviewFlag(
                ReviewKind.low_confidence_product,
                product_key,
                f"'{ident.query or p.barcode}' was matched to {p.display_name} with low confidence.",
                {
                    "method": ident.method,
                    "confidence": ident.confidence,
                    "matched_barcode": p.barcode,
                    "matched_name": p.display_name,
                },
            )
        )

    ocr_ev = orch.ocr_evidence
    if images and ocr_ev.ocr_available:
        issues = sorted({i for img in images for i in img.issues})
        if not ocr_ev.combined_ingredients_text.strip():
            flags.append(
                ReviewFlag(
                    ReviewKind.unreadable_label,
                    product_key,
                    f"No ingredient list could be read for {product_key}.",
                    {"image_issues": issues},
                )
            )
        elif ocr_ev.primary_confidence < MIN_SOURCE_CONFIDENCE:
            flags.append(
                ReviewFlag(
                    ReviewKind.unreadable_label,
                    product_key,
                    f"The label for {product_key} was read with low confidence.",
                    {
                        "ocr_confidence": round(ocr_ev.primary_confidence, 2),
                        "text": ocr_ev.combined_ingredients_text[:1000],
                        "image_issues": issues,
                    },
                )
            )
        elif not ocr_ev.found_heading:
            flags.append(
                ReviewFlag(
                    ReviewKind.incomplete_label,
                    product_key,
                    f"No 'Ingredients' heading was found on the label for {product_key}.",
                    {"text": ocr_ev.combined_ingredients_text[:1000]},
                )
            )
    return flags


def _finalize_packaged_analysis(
    *,
    db: Session,
    user: User,
    images: list[LoadedImage],
    product_name: str,
    web: httpx.Client | None,
    orch: OrchestratedOutcome,
    tracker: AnalysisStateTracker,
    timer: StageTimer,
    now: datetime,
) -> PackagedAnalysisOut:
    steps = [Step(name=n, status=st, detail=dt) for n, st, dt in orch.step_events]
    limitations: list[str] = []
    for i, img in enumerate(images, 1):
        for issue in img.issues:
            limitations.append(f"Photo {i}: {issue}" if len(images) > 1 else issue)
    limitations.extend(orch.dedup_notes)

    ocr_ev = orch.ocr_evidence
    if images and not ocr_ev.ocr_available:
        limitations.append("Text recognition is not available on this server; the label could not be read.")
    elif images and not ocr_ev.combined_ingredients_text.strip():
        limitations.append("No ingredient list could be read from the photos. Try a clear photo of the ingredients panel.")

    ident = orch.identity
    limitations.extend(ident.limitations)

    raw_ocr_text = "\n---\n".join(o.raw_text for o in ocr_ev.observations if o.raw_text.strip())

    # Reject mixed-product uploads BEFORE merging evidence, external lookups, or saving to history.
    if ident.state == IdentityState.MIXED_PRODUCTS:
        from app.engine.types import Conflict

        label = LabelInfo(
            ocr_available=ocr_ev.ocr_available,
            ingredients_found=False,
            heading_found=False,
            ingredients_text="",
            raw_text=raw_ocr_text,
            confidence=0.0,
            from_image=None,
            ai_interpretation=None,
            contains_declarations=[],
            may_contain_declarations=[],
            source_image_ids=[],
        )
        ctx = AnalysisContext(
            identity_confidence=0.0,
            identity_label=ident.guess_label or "Multiple products detected",
            limitations=list(dict.fromkeys(limitations)),
            stages=timer.stages(steps),
            started=timer.started,
        )
        result = analyze_for_user(db, user, [], ctx, use_llm=False, record=None)
        result.conflicts = [
            Conflict(
                id=f"mix{i}",
                kind="mixed_products",
                source_ids=[img.image_id for img in images],
                description=reason,
                resolution="Rejected: unrelated product photos were not merged.",
                handling="rejected",
                status="unresolved",
            )
            for i, reason in enumerate(ident.reasons, 1)
        ]
        detected_list = list(ident.detected_products)
        if detected_list:
            result.explanation = (
                f"Mixed products detected ({', '.join(detected_list)}). "
                "AllergyGuard cannot combine ingredients from different products into one check. "
                "Please upload photos of only one product at a time."
            )
        else:
            result.explanation = (
                "These photos appear to show different products. "
                "AllergyGuard cannot combine ingredients from different products into one check. "
                "Please upload photos of only one product at a time."
            )
        steps.append(Step(name="analysis", status="failed", detail="Mixed products rejected"))
        from app.core.ai_policy import AiDecisionDiagnostic, AiReasonCode

        mix_diag = AiDecisionDiagnostic(
            correlation_id=orch.analysis_id,
            task="ocr_interpretation",
            triggered=False,
            reason_code=AiReasonCode.MIXED_PRODUCTS_REJECTED,
            ocr_confidence=0.0,
            heading_found=False,
            label_complete=False,
            identity_state=ident.state.value,
            selected_provider="none",
        ).model_dump()
        return PackagedAnalysisOut(
            result=result,
            product=None,
            label=label,
            images=[
                ImageInfo(
                    width=i.width,
                    height=i.height,
                    sharpness=i.sharpness,
                    brightness=i.brightness,
                    issues=i.issues,
                    image_id=i.image_id,
                    contrast=i.contrast,
                    glare_ratio=i.glare_ratio,
                    quality_status=i.quality_status,
                    is_duplicate=i.is_duplicate,
                )
                for i in images
            ],
            steps=steps,
            product_candidates=[],
            needs_confirmation=False,
            analysis_id=orch.analysis_id,
            processing_state=tracker.state.value,
            identity_state=ident.state.value,
            alert_level=ident.alert_level.value,
            targeted_requests=list(ident.targeted_requests),
            vision_triggered=orch.vision_triggered,
            vision_reason=orch.vision_reason,
            detected_products=detected_list,
            ai_diagnostics=[mix_diag],
        )

    sources, agg_notes = EvidenceAggregator().aggregate(
        analysis_id=orch.analysis_id,
        ocr_evidence=ocr_ev,
        identity=ident,
        now=now,
    )
    limitations.extend(agg_notes)

    # Centralized selective AI escalation for OCR interpretation & diagnostics
    from app.core.ai_policy import (
        AiDecisionDiagnostic,
        AiReasonCode,
        evaluate_explanation_ai_need,
        evaluate_ocr_ai_need,
        remaining_openrouter_daily_budget,
    )
    from app.core.config import get_settings
    from app.core.llm import llm_service

    ai_diagnostics: list[dict] = []
    if orch.vision_triggered:
        ai_diagnostics.append(
            AiDecisionDiagnostic(
                correlation_id=orch.analysis_id,
                task="vision_identification",
                triggered=True,
                reason_code=AiReasonCode.OPENROUTER_SELECTED if orch.vision_guess else AiReasonCode.OPENROUTER_UNAVAILABLE,
                identity_state=ident.state.value,
                selected_provider=orch.vision_guess.provider if orch.vision_guess else get_settings().vision_provider,
                selected_model=llm_service.vision_model_name(),
                provider_available=llm_service.is_available(),
                remaining_daily_budget=remaining_openrouter_daily_budget(),
                validation_status="passed" if orch.vision_guess else "skipped",
                contributed_evidence=bool(orch.vision_guess and orch.vision_guess.product_name),
                extra={"vision_reason": orch.vision_reason},
            ).model_dump()
        )

    ai_interp_dict = None
    should_ocr_ai, ocr_reason = evaluate_ocr_ai_need(
        ingredients_text=ocr_ev.combined_ingredients_text,
        ocr_confidence=ocr_ev.primary_confidence,
        found_heading=ocr_ev.found_heading,
        cropped_or_incomplete=ocr_ev.cropped_or_incomplete,
    )
    if should_ocr_ai:
        ai_interp = llm_service.interpret_ocr_ingredients(ocr_ev.combined_ingredients_text)
        ai_interp_dict = ai_interp.model_dump() if ai_interp else None
        ai_diagnostics.append(
            AiDecisionDiagnostic(
                correlation_id=orch.analysis_id,
                task="ocr_interpretation",
                triggered=True,
                reason_code=ocr_reason,
                ocr_confidence=ocr_ev.primary_confidence,
                heading_found=ocr_ev.found_heading,
                label_complete=not ocr_ev.cropped_or_incomplete,
                identity_state=ident.state.value,
                selected_provider="openrouter",
                selected_model=llm_service.model_name(),
                provider_available=llm_service.is_available(),
                remaining_daily_budget=remaining_openrouter_daily_budget(),
                validation_status="passed" if ai_interp_dict else "failed",
                fallback_reason="" if ai_interp_dict else AiReasonCode.DETERMINISTIC_FALLBACK_USED.value,
                contributed_evidence=bool(ai_interp_dict),
            ).model_dump()
        )
    else:
        ai_diagnostics.append(
            AiDecisionDiagnostic(
                correlation_id=orch.analysis_id,
                task="ocr_interpretation",
                triggered=False,
                reason_code=ocr_reason,
                ocr_confidence=ocr_ev.primary_confidence,
                heading_found=ocr_ev.found_heading,
                label_complete=not ocr_ev.cropped_or_incomplete,
                identity_state=ident.state.value,
                selected_provider="none",
                remaining_daily_budget=remaining_openrouter_daily_budget(),
            ).model_dump()
        )

    label = LabelInfo(
        ocr_available=ocr_ev.ocr_available,
        ingredients_found=bool(ocr_ev.combined_ingredients_text.strip()),
        heading_found=ocr_ev.found_heading,
        ingredients_text=ocr_ev.combined_ingredients_text,
        raw_text=raw_ocr_text,
        confidence=ocr_ev.primary_confidence,
        from_image=ocr_ev.primary_index,
        ai_interpretation=ai_interp_dict,
        contains_declarations=[t for _, t in ocr_ev.contains_declarations],
        may_contain_declarations=[t for _, t in ocr_ev.may_contain_declarations],
        source_image_ids=list(ocr_ev.source_image_ids),
    )

    product_info = None
    snapshot_id = None
    p = ident.product
    if p is not None:
        product_info = ProductInfo(
            barcode=p.barcode,
            name=p.name,
            brand=p.brand,
            quantity=p.quantity,
            image_url=p.image_url,
            source_url=p.url,
            identification_method=ident.method or "barcode",
            identity_confidence=ident.confidence,
            confident=ident.authorizes_verified_product_db,
        )
        if ident.authorizes_verified_product_db and (p.ingredients_text or p.allergen_codes or p.trace_codes):
            snap, changes = record_snapshot(db, p)
            snapshot_id = snap.id
            if changes:
                limitations.append(
                    "This product's database record has changed since we last saw it ("
                    + "; ".join(changes)
                    + "). The product may have been reformulated: check the package label."
                )

    # External pages (only when we have brand + name)
    guess = orch.vision_guess
    identity = ProductIdentity(
        brand=p.brand if p else (guess.brand if guess else (ocr_ev.brands[0] if ocr_ev.brands else "")),
        name=p.name if p else (guess.product_name if guess else product_name.strip()),
        barcode=p.barcode if p else (orch.physical_barcodes[0] if orch.physical_barcodes else ""),
    )
    if web is not None and identity.brand and identity.name:
        sites = [(m.brand, m.domain, m.product_url_template) for m in db.scalars(select(ManufacturerSite)).all()]
        with timer("external_pages"):
            mfr = ManufacturerPageAdapter(web, sites).fetch(identity)
            found = list(mfr.sources)
            rejected = list((mfr.payload or {}).get("rejected", [])) if isinstance(mfr.payload, dict) else []
            if not found:
                search = WebSearchAdapter(web, search_provider(), sites).fetch(identity)
                found += search.sources
                if isinstance(search.payload, dict):
                    rejected += search.payload.get("rejected", [])
        for src in found:
            sources.append(src)
            record_page(db, identity, src)
        for url, why in rejected[:3]:
            limitations.append(f"A page was not used because it may describe a different product ({why}): {url}")
        failed = [r for r in (mfr,) if r.status.failed]
        steps.append(
            Step(
                name="external_pages",
                status="failed" if failed and not found else ("done" if found else "skipped"),
                detail=(f"{len(found)} page(s) used" + (f", {len(rejected)} rejected" if rejected else ""))
                if (found or rejected)
                else mfr.detail,
            )
        )
        if failed and not found:
            limitations.append("The manufacturer's website could not be reached.")

    if p and ident.authorizes_verified_product_db:
        identity_label = p.display_name
    elif p:
        identity_label = f"{ident.guess_label or p.display_name} (possible match: {p.display_name})"
    else:
        identity_label = ident.guess_label or product_name.strip()

    tracker.transition(ProcessingState.ASSESSMENT_PENDING)
    ctx = AnalysisContext(
        identity_confidence=ident.confidence if p else None,
        identity_label=identity_label,
        limitations=list(dict.fromkeys(limitations)),
        stages=timer.stages(steps),
        started=timer.started,
    )
    use_expl_ai, expl_reason = evaluate_explanation_ai_need(
        allow_llm_explanation=get_settings().use_llm_explanations_by_default
    )
    result = analyze_for_user(
        db,
        user,
        sources,
        ctx,
        use_llm=use_expl_ai,
        record=AssessmentLink(
            kind="packaged",
            barcode=p.barcode if (p and ident.authorizes_verified_product_db) else None,
            product_snapshot_id=snapshot_id,
        ),
    )
    ai_diagnostics.append(
        AiDecisionDiagnostic(
            correlation_id=orch.analysis_id,
            task="explanation",
            triggered=use_expl_ai and result.explanation_source == "llm",
            reason_code=expl_reason,
            identity_state=ident.state.value,
            selected_provider="openrouter" if result.explanation_source == "llm" else "none",
            selected_model=llm_service.model_name() if result.explanation_source == "llm" else "",
            provider_available=llm_service.is_available(),
            remaining_daily_budget=remaining_openrouter_daily_budget(),
            validation_status="passed" if result.explanation_source == "llm" else "not_applicable",
            fallback_reason="" if use_expl_ai else expl_reason.value,
            contributed_evidence=False,
        ).model_dump()
    )
    queue_flags_later(_review_flags(ident, orch, images, identity_label), result.assessment_id)
    tracker.transition(ProcessingState.COMPLETED)
    steps.append(Step(name="analysis", status="done", detail=result.overall_label))

    return PackagedAnalysisOut(
        result=result,
        product=product_info,
        label=label,
        images=[
            ImageInfo(
                width=i.width,
                height=i.height,
                sharpness=i.sharpness,
                brightness=i.brightness,
                issues=i.issues,
                image_id=i.image_id,
                contrast=i.contrast,
                glare_ratio=i.glare_ratio,
                quality_status=i.quality_status,
                is_duplicate=i.is_duplicate,
            )
            for i in images
        ],
        steps=steps,
        product_candidates=[ProductCandidate(**c.model_dump()) for c in ident.candidates] if ident.needs_confirmation else [],
        needs_confirmation=ident.needs_confirmation,
        analysis_id=orch.analysis_id,
        processing_state=tracker.state.value,
        identity_state=ident.state.value,
        alert_level=ident.alert_level.value,
        targeted_requests=list(ident.targeted_requests),
        vision_triggered=orch.vision_triggered,
        vision_reason=orch.vision_reason,
        detected_products=list(ident.detected_products),
        ai_diagnostics=ai_diagnostics,
    )


async def run_packaged_pipeline_async(
    db: Session,
    user: User,
    images: list[LoadedImage],
    barcode: str = "",
    product_name: str = "",
    off: OpenFoodFactsClient | None = None,
    use_vision: bool = True,
    web: httpx.Client | None = None,
    tracker: AnalysisStateTracker | None = None,
) -> PackagedAnalysisOut:
    now = utcnow()
    timer = StageTimer()
    state = tracker or AnalysisStateTracker()

    def _saved_copy(code: str):
        return saved_copy(db, code)

    with image_job() if images else nullcontext():
        orch = await orchestrate_packaged_processing(
            images=images,
            barcode_input=barcode,
            product_name=product_name,
            adapter=OpenFoodFactsAdapter(off),
            use_vision=use_vision,
            saved_copy_lookup=_saved_copy,
            tracker=state,
            timer=timer,
        )

    return _finalize_packaged_analysis(
        db=db,
        user=user,
        images=images,
        product_name=product_name,
        web=web,
        orch=orch,
        tracker=state,
        timer=timer,
        now=now,
    )


def run_packaged_pipeline(
    db: Session,
    user: User,
    images: list[LoadedImage],
    barcode: str = "",
    product_name: str = "",
    off: OpenFoodFactsClient | None = None,
    use_vision: bool = True,
    web: httpx.Client | None = None,
    tracker: AnalysisStateTracker | None = None,
) -> PackagedAnalysisOut:
    return asyncio.run(
        run_packaged_pipeline_async(
            db=db,
            user=user,
            images=images,
            barcode=barcode,
            product_name=product_name,
            off=off,
            use_vision=use_vision,
            web=web,
            tracker=tracker,
        )
    )
