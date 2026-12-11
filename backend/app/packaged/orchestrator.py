"""Async parallel-first, progressive-resolution orchestrator for packaged-food analysis.

Execution flow:
1. Deduplicate validated images by SHA-256 while preserving order & metadata.
2. Launch independent barcode decoding and Tesseract OCR concurrently across unique images
   using bounded ThreadPoolExecutor + separate asyncio semaphores & explicit timeouts.
3. As soon as barcode tasks finish (without waiting for all OCR), start progressive barcode
   product lookup.
4. Evaluate conditional vision escalation immediately once barcode + lookup results arrive;
   launch vision concurrently while remaining OCR tasks continue if escalation is needed.
5. Merge all OCR observations (preserving provenance), re-check OCR-vs-barcode conflicts,
   resolve identity exclusively via IdentityResolver, and aggregate evidence via EvidenceAggregator.
6. Optimistic version + cancellation guards ensure late worker results cannot overwrite newer state,
   and SQLAlchemy sessions are never shared across concurrent tasks.
"""

from __future__ import annotations

import asyncio
import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Callable

from app.core.config import get_settings
from app.core.timing import StageTimer
from app.packaged.barcode import BarcodeObservation, BarcodeScanResult, normalize_barcode, scan_image_barcodes
from app.packaged.identity import (
    EvidenceAggregator,
    IdentityDecision,
    IdentityResolver,
    IdentityState,
    ImageIdentitySignal,
)
from app.packaged.images import LoadedImage, deduplicate_loaded_images
from app.packaged.ocr import MergedOcrEvidence, OcrObservation, merge_ocr_observations, run_ocr_with_provenance
from app.packaged.off import OffProduct
from app.packaged.vision import ProductGuess, identify_product, should_escalate_to_vision
from app.sources.base import AdapterStatus
from app.sources.open_food_facts import OpenFoodFactsAdapter

log = logging.getLogger(__name__)

_EXECUTOR_LOCK = threading.Lock()
_EXECUTOR: ThreadPoolExecutor | None = None


def _get_executor() -> ThreadPoolExecutor:
    global _EXECUTOR
    with _EXECUTOR_LOCK:
        if _EXECUTOR is None:
            s = get_settings()
            workers = max(2, s.barcode_concurrency_limit + s.ocr_concurrency_limit)
            _EXECUTOR = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="ag-pkg")
        return _EXECUTOR


class ProcessingState(str, Enum):
    UPLOADED = "UPLOADED"
    VALIDATING = "VALIDATING"
    PROCESSING = "PROCESSING"
    IDENTITY_PENDING = "IDENTITY_PENDING"
    VISION_PENDING = "VISION_PENDING"
    IDENTITY_CONFIRMED = "IDENTITY_CONFIRMED"
    IDENTITY_AMBIGUOUS = "IDENTITY_AMBIGUOUS"
    NEEDS_USER_INPUT = "NEEDS_USER_INPUT"
    ASSESSMENT_PENDING = "ASSESSMENT_PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class AnalysisStateTracker:
    """Optimistic-versioned finite-state machine for a single packaged analysis."""

    def __init__(self, analysis_id: str | None = None) -> None:
        self.analysis_id = analysis_id or str(uuid.uuid4())
        self.state = ProcessingState.UPLOADED
        self.version = 1
        self._cancelled = False
        self._lock = threading.Lock()

    def cancel(self) -> None:
        with self._lock:
            self._cancelled = True
            self.state = ProcessingState.CANCELLED
            self.version += 1

    @property
    def is_cancelled(self) -> bool:
        with self._lock:
            return self._cancelled

    def transition(self, next_state: ProcessingState, expected_version: int | None = None) -> bool:
        with self._lock:
            if self._cancelled and next_state != ProcessingState.CANCELLED:
                return False
            if expected_version is not None and self.version != expected_version:
                return False
            self.state = next_state
            self.version += 1
            return True


@dataclass(frozen=True)
class OrchestratedOutcome:
    analysis_id: str
    processing_state: ProcessingState
    version: int
    unique_images: tuple[LoadedImage, ...]
    dedup_notes: tuple[str, ...]
    physical_barcodes: tuple[str, ...]
    barcode_observations: tuple[BarcodeObservation, ...]
    barcode_available: bool
    ocr_evidence: MergedOcrEvidence
    vision_guess: ProductGuess | None
    vision_triggered: bool
    vision_reason: str
    identity: IdentityDecision
    step_events: tuple[tuple[str, str, str], ...]  # (name, status, detail)


FAILURE_MESSAGES = {
    AdapterStatus.rate_limited: "The product database is busy (too many requests), so it was not used. Try again in a minute.",
    AdapterStatus.malformed: "The product database returned data that could not be read, so it was not used.",
    AdapterStatus.unavailable: "The product database could not be reached, so only the label photo was used.",
}


async def _run_bounded(
    sem: asyncio.Semaphore,
    timeout: float,
    fn,
    *args,
):
    async with sem:
        loop = asyncio.get_running_loop()
        return await asyncio.wait_for(
            loop.run_in_executor(_get_executor(), fn, *args),
            timeout=timeout,
        )


async def orchestrate_packaged_processing(
    *,
    images: list[LoadedImage],
    barcode_input: str = "",
    product_name: str = "",
    adapter: OpenFoodFactsAdapter,
    use_vision: bool = True,
    saved_copy_lookup: Callable[[str], tuple[OffProduct, object] | None] | None = None,
    tracker: AnalysisStateTracker | None = None,
    timer: StageTimer | None = None,
) -> OrchestratedOutcome:
    s = get_settings()
    state = tracker or AnalysisStateTracker()
    state.transition(ProcessingState.VALIDATING)
    unique_images, dedup_notes = deduplicate_loaded_images(images)

    step_events: list[tuple[str, str, str]] = []
    barcodes: list[str] = []
    barcode_invalid_note = ""
    if barcode_input.strip():
        norm = normalize_barcode(barcode_input)
        if norm:
            barcodes.append(norm)
        else:
            barcode_invalid_note = "The barcode entered is not a valid EAN/UPC number and was ignored."

    state.transition(ProcessingState.PROCESSING)

    barcode_sem = asyncio.Semaphore(max(1, s.barcode_concurrency_limit))
    ocr_sem = asyncio.Semaphore(max(1, s.ocr_concurrency_limit))
    lookup_sem = asyncio.Semaphore(max(1, s.product_lookup_concurrency_limit))
    vision_sem = asyncio.Semaphore(max(1, s.vision_concurrency_limit))

    # Stage 2: Launch barcode decoding and OCR concurrently across all unique images
    t_stage2 = time.perf_counter()
    barcode_tasks = [
        asyncio.create_task(
            _run_bounded(barcode_sem, s.barcode_timeout_seconds, scan_image_barcodes, img.image, img.image_id, img.index)
        )
        for img in unique_images
    ]
    ocr_tasks = [
        asyncio.create_task(
            _run_bounded(ocr_sem, s.ocr_timeout_seconds, run_ocr_with_provenance, img.image, img.image_id, img.index)
        )
        for img in unique_images
    ]

    # Wait ONLY for barcode tasks first (do NOT block on OCR!)
    barcode_results: list[BarcodeScanResult] = []
    if barcode_tasks:
        raw_bc = await asyncio.gather(*barcode_tasks, return_exceptions=True)
        for idx, res in enumerate(raw_bc):
            if isinstance(res, asyncio.TimeoutError):
                barcode_results.append(BarcodeScanResult(available=False, error="barcode_timeout"))
            elif isinstance(res, Exception):
                barcode_results.append(BarcodeScanResult(available=False, error=type(res).__name__))
            else:
                barcode_results.append(res)
    if timer is not None:
        timer.ms["barcode"] = max(1, round((time.perf_counter() - t_stage2) * 1000)) if unique_images else 0

    barcode_available = True if not unique_images else any(r.available for r in barcode_results)
    barcode_observations: list[BarcodeObservation] = []
    for r in barcode_results:
        barcode_observations.extend(r.observations)
        for code in r.valid_codes:
            if code not in barcodes:
                barcodes.append(code)

    if barcodes:
        step_events.append(("barcode", "done", ", ".join(barcodes)))
    elif unique_images and not barcode_available:
        step_events.append(("barcode", "failed", "Barcode decoder unavailable or timed out."))
    else:
        step_events.append(("barcode", "skipped", "No barcode found."))

    # Stage 3A: Progressive barcode lookup (starts immediately while OCR is still running)
    state.transition(ProcessingState.IDENTITY_PENDING)
    barcode_product: OffProduct | None = None
    barcode_saved_from: datetime | None = None
    barcode_lookup_failed = False
    barcode_failure_msg = ""

    t_lookup = time.perf_counter()
    if adapter.client is not None and barcodes:
        for code in barcodes:
            try:
                res = await _run_bounded(lookup_sem, s.product_lookup_timeout_seconds, adapter.lookup, code)
            except asyncio.TimeoutError:
                barcode_lookup_failed = True
                barcode_failure_msg = FAILURE_MESSAGES[AdapterStatus.unavailable]
                step_events.append(("product_lookup", "failed", "Product database unavailable."))
                continue
            except Exception:
                barcode_lookup_failed = True
                barcode_failure_msg = FAILURE_MESSAGES[AdapterStatus.unavailable]
                step_events.append(("product_lookup", "failed", "Product database unavailable."))
                continue

            if res.status.failed:
                saved = saved_copy_lookup(code) if saved_copy_lookup else None
                if saved is not None:
                    barcode_product, snap = saved
                    barcode_saved_from = getattr(snap, "last_seen", None)
                    barcode_lookup_failed = False
                    step_events.append(("product_lookup", "done", f"Used saved copy for barcode {code}."))
                    break
                barcode_lookup_failed = True
                barcode_failure_msg = FAILURE_MESSAGES.get(res.status, FAILURE_MESSAGES[AdapterStatus.unavailable])
                step_events.append(("product_lookup", "failed", f"Product database {res.status.value.replace('_', ' ')}."))
            elif res.status == AdapterStatus.ok and res.payload is not None:
                barcode_product = res.payload
                barcode_lookup_failed = False
                step_events.append(("product_lookup", "done", res.detail))
                break
    if timer is not None:
        timer.ms["product_lookup"] = max(1, round((time.perf_counter() - t_lookup) * 1000)) if barcodes else 0

    # Stage 4A: Early conditional vision decision while OCR may still be running
    poor_quality = bool(unique_images) and all(img.quality_status == "poor" for img in unique_images)
    esc = should_escalate_to_vision(
        has_images=bool(unique_images),
        use_vision=use_vision,
        physical_barcodes=barcodes,
        barcode_lookup_failed=barcode_lookup_failed,
        barcode_product_found=barcode_product is not None,
        barcode_product_complete=bool(barcode_product and (barcode_product.ingredients_text or barcode_product.allergen_codes)),
        product_brand=barcode_product.brand if barcode_product else "",
        product_name=barcode_product.name if barcode_product else "",
        product_variant=barcode_product.quantity if barcode_product else "",
        user_product_name=product_name,
        poor_image_quality=poor_quality,
    )

    vision_task: asyncio.Task | None = None
    vision_triggered = False
    vision_reason = esc.reason
    if esc.should_run:
        vision_triggered = True
        state.transition(ProcessingState.VISION_PENDING)
        vision_task = asyncio.create_task(
            _run_bounded(vision_sem, s.vision_timeout_seconds, identify_product, [img.image for img in unique_images])
        )

    # Wait for OCR tasks to complete
    ocr_observations: list[OcrObservation] = []
    if ocr_tasks:
        raw_ocr = await asyncio.gather(*ocr_tasks, return_exceptions=True)
        for idx, res in enumerate(raw_ocr):
            img = unique_images[idx]
            if isinstance(res, asyncio.TimeoutError):
                ocr_observations.append(
                    OcrObservation(img.image_id, img.index, "", 0.0, available=False, error="ocr_timeout", cropped_or_incomplete=True)
                )
            elif isinstance(res, Exception):
                ocr_observations.append(
                    OcrObservation(img.image_id, img.index, "", 0.0, available=False, error=type(res).__name__, cropped_or_incomplete=True)
                )
            else:
                ocr_observations.append(res)
    if timer is not None:
        timer.ms["ocr"] = max(1, round((time.perf_counter() - t_stage2) * 1000)) if unique_images else 0

    ocr_evidence = merge_ocr_observations(ocr_observations)
    if unique_images and not ocr_evidence.ocr_available:
        step_events.append(("ocr", "failed", "OCR engine unavailable or timed out."))
    elif ocr_evidence.combined_ingredients_text.strip():
        p_idx = (ocr_evidence.primary_index or 0) + 1
        step_events.append(("ocr", "done", f"Read text from photo {p_idx}."))
    elif unique_images:
        step_events.append(("ocr", "done", "No ingredient text found."))
    else:
        step_events.append(("ocr", "skipped", "No photos provided."))

    # Stage 4B: Re-evaluate conditional vision if OCR revealed a brand/variant conflict with barcode record
    if not vision_triggered and use_vision and unique_images and barcode_product is not None:
        esc_post = should_escalate_to_vision(
            has_images=True,
            use_vision=use_vision,
            physical_barcodes=barcodes,
            barcode_lookup_failed=barcode_lookup_failed,
            barcode_product_found=True,
            barcode_product_complete=bool(barcode_product.ingredients_text or barcode_product.allergen_codes),
            ocr_brand=ocr_evidence.brands[0] if ocr_evidence.brands else "",
            ocr_product_name=ocr_evidence.product_names[0] if ocr_evidence.product_names else "",
            ocr_variant=ocr_evidence.variants[0] if ocr_evidence.variants else "",
            product_brand=barcode_product.brand,
            product_name=barcode_product.name,
            product_variant=barcode_product.quantity,
            user_product_name=product_name,
            poor_image_quality=poor_quality,
        )
        if esc_post.should_run:
            vision_triggered = True
            vision_reason = esc_post.reason
            state.transition(ProcessingState.VISION_PENDING)
            vision_task = asyncio.create_task(
                _run_bounded(vision_sem, s.vision_timeout_seconds, identify_product, [img.image for img in unique_images])
            )

    vision_guess: ProductGuess | None = None
    t_vis = time.perf_counter()
    if vision_task is not None:
        try:
            vision_guess = await vision_task
            step_events.append(
                (
                    "image_recognition",
                    "done" if vision_guess else "skipped",
                    (f"{vision_guess.brand} {vision_guess.product_name}".strip() or "Not recognised")
                    if vision_guess
                    else "Image recognition is not configured or unavailable.",
                )
            )
        except (asyncio.TimeoutError, Exception) as exc:
            log.warning("Vision task failed (%s); continuing without vision.", type(exc).__name__)
            step_events.append(("image_recognition", "failed", "Vision recognition timed out or failed."))
        if timer is not None:
            timer.ms["image_recognition"] = max(1, round((time.perf_counter() - t_vis) * 1000))
    else:
        step_events.append(("image_recognition", "skipped", f"Vision skipped ({vision_reason})."))
        if timer is not None:
            timer.ms["image_recognition"] = 0

    # Build per-image identity signals from barcodes + OCR before lookup/merging
    user_bc = normalize_barcode(barcode_input) or ""
    image_signals: list[ImageIdentitySignal] = []
    for idx, img in enumerate(unique_images):
        bc_codes = tuple(barcode_results[idx].valid_codes) if idx < len(barcode_results) else ()
        obs = ocr_observations[idx] if idx < len(ocr_observations) else None
        image_signals.append(
            ImageIdentitySignal(
                image_id=img.image_id,
                image_index=img.index,
                barcodes=bc_codes,
                brand=obs.brand if obs else "",
                product_name=obs.product_name if obs else "",
                variant=obs.variant if obs else "",
                net_quantity=obs.net_quantity if obs else "",
                ingredients_text=obs.ingredients_text if obs else "",
                contains_text=obs.contains_text if obs else "",
                panel_role=obs.panel_role if obs else "",
            )
        )

    pre_mixed = IdentityResolver.check_cross_image_consistency(image_signals, user_barcode=user_bc)

    # Stage 3B: Progressive name search when barcode lookup didn't produce a usable product (skip if mixed!)
    search_products: list[OffProduct] = []
    search_query = ""
    search_method = ""
    search_base_conf = 0.0
    search_failed_msg = ""

    if not pre_mixed.is_mixed and barcode_product is None and adapter.client is not None:
        if vision_guess and vision_guess.is_packaged_food and (vision_guess.brand or vision_guess.product_name):
            search_query = " ".join(p for p in (vision_guess.brand, vision_guess.product_name, vision_guess.variant) if p)
            search_method = "image_recognition"
            search_base_conf = vision_guess.confidence
        elif product_name.strip():
            search_query = product_name.strip()
            search_method = "name_search"
            search_base_conf = 0.9
        elif ocr_evidence.brands or ocr_evidence.product_names:
            search_query = " ".join(ocr_evidence.brands[:1] + ocr_evidence.product_names[:1]).strip()
            search_method = "ocr_name_search"
            search_base_conf = 0.75

        if search_query:
            try:
                sr = await _run_bounded(lookup_sem, s.product_lookup_timeout_seconds, adapter.search, search_query)
                if sr.status.failed:
                    search_failed_msg = FAILURE_MESSAGES.get(sr.status, FAILURE_MESSAGES[AdapterStatus.unavailable])
                    step_events.append(("product_lookup", "failed", f"Product database {sr.status.value.replace('_', ' ')}."))
                else:
                    search_products = list(sr.payload or [])
                    step_events.append(("product_lookup", "done", f"Searched '{search_query}' ({len(search_products)} candidate(s))."))
            except (asyncio.TimeoutError, Exception):
                search_failed_msg = FAILURE_MESSAGES[AdapterStatus.unavailable]
                step_events.append(("product_lookup", "failed", "Product database search timed out."))
        elif not any(n == "product_lookup" for n, _, _ in step_events):
            step_events.append(("product_lookup", "skipped", "No barcode or product name to look up."))
    elif adapter.client is None and not any(n == "product_lookup" for n, _, _ in step_events):
        step_events.append(("product_lookup", "skipped", "Product database lookup is disabled."))

    # Stage 5: Single authoritative IdentityResolver decision
    identity = IdentityResolver().resolve(
        physical_barcodes=barcodes,
        barcode_observations=barcode_observations,
        barcode_product=barcode_product,
        barcode_saved_from=barcode_saved_from,
        barcode_lookup_failed=barcode_lookup_failed,
        barcode_failure_msg=barcode_failure_msg,
        search_products=search_products,
        search_query=search_query,
        search_method=search_method,
        search_base_confidence=search_base_conf,
        search_failed_msg=search_failed_msg,
        ocr_evidence=ocr_evidence,
        vision_guess=vision_guess,
        user_product_name=product_name,
        images=unique_images,
        image_signals=image_signals,
        user_barcode=user_bc,
    )

    if identity.state == IdentityState.MIXED_PRODUCTS:
        state.transition(ProcessingState.FAILED)
    elif identity.state == IdentityState.CONFIRMED:
        state.transition(ProcessingState.IDENTITY_CONFIRMED)
    elif identity.state == IdentityState.AMBIGUOUS:
        state.transition(ProcessingState.IDENTITY_AMBIGUOUS)
    else:
        state.transition(ProcessingState.NEEDS_USER_INPUT)

    all_notes = ([barcode_invalid_note] if barcode_invalid_note else []) + dedup_notes
    return OrchestratedOutcome(
        analysis_id=state.analysis_id,
        processing_state=state.state,
        version=state.version,
        unique_images=tuple(unique_images),
        dedup_notes=tuple(all_notes),
        physical_barcodes=tuple(barcodes),
        barcode_observations=tuple(barcode_observations),
        barcode_available=barcode_available,
        ocr_evidence=ocr_evidence,
        vision_guess=vision_guess,
        vision_triggered=vision_triggered,
        vision_reason=vision_reason,
        identity=identity,
        step_events=tuple(step_events),
    )
