"""Authoritative IdentityResolver and provenance-preserving EvidenceAggregator."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from pydantic import BaseModel

from app.core.similarity import name_similarity
from app.engine.types import (
    MIN_IDENTITY_CONFIDENCE,
    MIN_SOURCE_CONFIDENCE,
    AuthorityState,
    CrossContactDecl,
    EvidenceSource,
    PanelRole,
    SourceType,
)
from app.packaged.barcode import BarcodeObservation
from app.packaged.images import LoadedImage
from app.packaged.ocr import MergedOcrEvidence
from app.packaged.off import OffProduct
from app.packaged.vision import ProductGuess
from app.sources.open_food_facts import OpenFoodFactsAdapter

BARCODE_CONFIDENCE = 0.95
MIN_SEARCH_SIMILARITY = 0.5
AMBIGUITY_MARGIN = 0.1
AMBIGUOUS_CONFIDENCE_CAP = 0.6
PROBABLE_CONFIDENCE_CAP = 0.78


class IdentityState(str, Enum):
    CONFIRMED = "CONFIRMED"
    PROBABLE = "PROBABLE"
    AMBIGUOUS = "AMBIGUOUS"
    UNIDENTIFIED = "UNIDENTIFIED"
    MIXED_PRODUCTS = "MIXED_PRODUCTS"


class AlertLevel(str, Enum):
    SUCCESS = "SUCCESS"
    NEEDS_ATTENTION = "NEEDS_ATTENTION"
    BLOCKED = "BLOCKED"


class CandidateMatch(BaseModel):
    barcode: str
    name: str
    similarity: float


@dataclass(frozen=True)
class ImageIdentitySignal:
    image_id: str
    image_index: int
    barcodes: tuple[str, ...] = ()
    brand: str = ""
    product_name: str = ""
    variant: str = ""
    net_quantity: str = ""
    ingredients_text: str = ""
    contains_text: str = ""
    panel_role: str = ""
    vision_brand: str = ""
    vision_product_name: str = ""
    vision_variant: str = ""

    @property
    def display_label(self) -> str:
        vis = " ".join(p for p in (self.vision_brand, self.vision_product_name, self.vision_variant) if p).strip()
        if vis:
            return vis
        ocr = " ".join(p for p in (self.brand, self.product_name) if p).strip()
        if ocr:
            return ocr
        if self.barcodes:
            return f"Barcode {self.barcodes[0]}"
        return ""


@dataclass(frozen=True)
class MixedProductCheck:
    is_mixed: bool = False
    is_ambiguous: bool = False
    reasons: tuple[str, ...] = ()
    detected_products: tuple[str, ...] = ()


@dataclass(frozen=True)
class IdentityDecision:
    state: IdentityState
    product: OffProduct | None = None
    method: str = ""
    confidence: float = 0.0
    guess_label: str = ""
    query: str = ""
    reasons: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    candidates: tuple[CandidateMatch, ...] = ()
    needs_confirmation: bool = False
    targeted_requests: tuple[str, ...] = ()
    alert_level: AlertLevel = AlertLevel.SUCCESS
    saved_copy_from: datetime | None = None
    detected_products: tuple[str, ...] = ()

    @property
    def authorizes_verified_product_db(self) -> bool:
        """Only CONFIRMED identity authorizes product-specific DB evidence."""
        return self.state == IdentityState.CONFIRMED and self.product is not None


def rank_products(products: list[OffProduct], query: str) -> list[tuple[OffProduct, float]]:
    scored: dict[str, tuple[OffProduct, float]] = {}
    for p in products:
        sim = max(name_similarity(query, p.display_name), name_similarity(query, f"{p.brand} {p.name}"))
        if p.barcode not in scored or sim > scored[p.barcode][1]:
            scored[p.barcode] = (p, sim)
    return sorted(scored.values(), key=lambda x: -x[1])


def _targeted_requests_for(
    *,
    state: IdentityState,
    has_images: bool,
    barcodes: list[str],
    ocr_evidence: MergedOcrEvidence,
    images: list[LoadedImage],
    conflicts: list[str],
) -> list[str]:
    reqs: list[str] = []
    if conflicts:
        reqs.append("The product record conflicts with the uploaded package. Please confirm the correct product.")
    if not barcodes and has_images and state != IdentityState.CONFIRMED:
        reqs.append("We couldn't read the barcode. Please upload a clearer barcode photograph or enter the product name.")
    if state == IdentityState.AMBIGUOUS and not conflicts:
        reqs.append("The product variant could not be confirmed. Please verify the flavour shown on the package.")
    if state == IdentityState.UNIDENTIFIED and not reqs:
        reqs.append("We couldn't identify this product reliably. Please provide another photograph or enter the product details.")
    if has_images and ocr_evidence.ocr_available:
        if not ocr_evidence.combined_ingredients_text.strip():
            if any("blurry" in iss.lower() for img in images for iss in img.issues):
                reqs.append("The ingredient list is blurry. Please upload a close-up of the back label.")
            else:
                reqs.append("No ingredient list could be read. Please upload a clear photograph of the back label.")
        elif ocr_evidence.cropped_or_incomplete:
            reqs.append("The Contains / May contain statement may be incomplete. Please upload a clear photograph of that section.")
    return list(dict.fromkeys(reqs))


def _ingredient_tokens(text: str) -> set[str]:
    import re

    items = [re.sub(r"[^a-z0-9\s]", "", p.lower()).strip() for p in text.split(",")]
    return {x for x in items if len(x) >= 3}


class IdentityResolver:
    """Single authoritative decision-maker for packaged-food product identity."""

    @staticmethod
    def check_cross_image_consistency(
        signals: list[ImageIdentitySignal],
        *,
        user_barcode: str = "",
    ) -> MixedProductCheck:
        if not signals:
            return MixedProductCheck()

        reasons: list[str] = []
        ambiguous_reasons: list[str] = []
        detected = [s.display_label for s in signals if s.display_label]

        # 1. Single-image or multi-image barcode vs user-entered barcode
        if user_barcode:
            for s in signals:
                if s.barcodes and user_barcode not in s.barcodes:
                    reasons.append(
                        f"Photo {s.image_index + 1} has barcode {s.barcodes[0]}, which conflicts with entered barcode {user_barcode}."
                    )

        if len(signals) <= 1:
            return MixedProductCheck(
                is_mixed=bool(reasons),
                reasons=tuple(dict.fromkeys(reasons)),
                detected_products=tuple(dict.fromkeys(detected)),
            )

        # 2. Pairwise comparison across unique images
        for i in range(len(signals)):
            for j in range(i + 1, len(signals)):
                a, b = signals[i], signals[j]
                pa, pb = a.image_index + 1, b.image_index + 1

                # Contradictory valid physical barcodes
                if a.barcodes and b.barcodes and set(a.barcodes).isdisjoint(set(b.barcodes)):
                    reasons.append(
                        f"Photo {pa} (barcode {a.barcodes[0]}) and Photo {pb} (barcode {b.barcodes[0]}) belong to different products."
                    )

                # Incompatible brand / product name
                la = " ".join(p for p in (a.vision_brand or a.brand, a.vision_product_name or a.product_name) if p).strip()
                lb = " ".join(p for p in (b.vision_brand or b.brand, b.vision_product_name or b.product_name) if p).strip()
                if len(la) >= 4 and len(lb) >= 4:
                    sim = name_similarity(la, lb)
                    if sim < 0.35:
                        reasons.append(
                            f"Photo {pa} ('{la}') and Photo {pb} ('{lb}') appear to be different products."
                        )

                # Incompatible variant
                va = (a.vision_variant or a.variant).strip().lower()
                vb = (b.vision_variant or b.variant).strip().lower()
                if va and vb and va != vb:
                    ambiguous_reasons.append(
                        f"Photo {pa} shows variant '{va}' while Photo {pb} shows '{vb}'."
                    )

                # Multiple distinct ingredient panels with very low overlap
                ta = _ingredient_tokens(a.ingredients_text)
                tb = _ingredient_tokens(b.ingredients_text)
                if len(ta) >= 3 and len(tb) >= 3:
                    overlap = len(ta & tb) / max(1, min(len(ta), len(tb)))
                    if overlap < 0.25:
                        reasons.append(
                            f"Photo {pa} and Photo {pb} contain incompatible ingredient lists ({overlap:.0%} overlap)."
                        )
                    elif overlap < 0.45 and not (a.barcodes and b.barcodes and not set(a.barcodes).isdisjoint(set(b.barcodes))):
                        ambiguous_reasons.append(
                            f"Photo {pa} and Photo {pb} have partially different ingredient lists ({overlap:.0%} overlap); please confirm they are the same product."
                        )

        return MixedProductCheck(
            is_mixed=bool(reasons),
            is_ambiguous=bool(ambiguous_reasons) and not bool(reasons),
            reasons=tuple(dict.fromkeys(reasons or ambiguous_reasons)),
            detected_products=tuple(dict.fromkeys(detected)),
        )

    def resolve(
        self,
        *,
        physical_barcodes: list[str],
        barcode_observations: list[BarcodeObservation],
        barcode_product: OffProduct | None,
        barcode_saved_from: datetime | None,
        barcode_lookup_failed: bool,
        barcode_failure_msg: str,
        search_products: list[OffProduct],
        search_query: str,
        search_method: str,
        search_base_confidence: float,
        search_failed_msg: str,
        ocr_evidence: MergedOcrEvidence,
        vision_guess: ProductGuess | None,
        user_product_name: str,
        images: list[LoadedImage],
        image_signals: list[ImageIdentitySignal] | None = None,
        user_barcode: str = "",
    ) -> IdentityDecision:
        reasons: list[str] = []
        conflicts: list[str] = list(ocr_evidence.conflicts)
        limitations: list[str] = []

        # 0. Cross-image mixed-product check BEFORE merging or trusting any product identity
        mixed = self.check_cross_image_consistency(image_signals or [], user_barcode=user_barcode)
        if mixed.is_mixed:
            products_note = (
                f" Detected products: {', '.join(mixed.detected_products)}."
                if mixed.detected_products
                else ""
            )
            return IdentityDecision(
                state=IdentityState.MIXED_PRODUCTS,
                product=None,
                method="",
                confidence=0.0,
                guess_label=", ".join(mixed.detected_products),
                query="",
                reasons=mixed.reasons,
                conflicts=mixed.reasons,
                limitations=mixed.reasons,
                needs_confirmation=False,
                targeted_requests=(
                    f"These photos appear to show different products and cannot be combined safely.{products_note} Upload photos of only one product at a time.",
                ),
                alert_level=AlertLevel.BLOCKED,
                detected_products=mixed.detected_products,
            )
        if mixed.is_ambiguous:
            conflicts.extend(mixed.reasons)
            limitations.extend(mixed.reasons)

        if barcode_failure_msg:
            limitations.append(barcode_failure_msg)
        if search_failed_msg:
            limitations.append(search_failed_msg)

        # Notice: AI-suggested barcode is NEVER treated as a physical barcode!
        if vision_guess and vision_guess.barcode_digits and not physical_barcodes:
            reasons.append("AI vision suggested a barcode number, but it was not physically decoded and is not treated as trusted.")

        guess_label = ""
        if vision_guess and vision_guess.is_packaged_food and (vision_guess.brand or vision_guess.product_name):
            guess_label = " ".join(p for p in (vision_guess.brand, vision_guess.product_name, vision_guess.variant, vision_guess.size) if p).strip()
        elif user_product_name.strip():
            guess_label = user_product_name.strip()

        # 1. Evaluate physical barcode + database record
        if physical_barcodes and barcode_product is not None:
            rec_label = " ".join(p for p in (barcode_product.brand, barcode_product.name) if p).strip()
            # Check for brand/name/variant conflicts against OCR or user input
            if rec_label and user_product_name.strip():
                if name_similarity(user_product_name.strip(), rec_label) < 0.45:
                    conflicts.append(
                        f"Typed product name '{user_product_name.strip()}' does not match barcode record '{barcode_product.display_name}'."
                    )
            if rec_label and (ocr_evidence.brands or ocr_evidence.product_names):
                ocr_label = " ".join(p for p in (ocr_evidence.brands[:1] + ocr_evidence.product_names[:1])).strip()
                if ocr_label and name_similarity(ocr_label, rec_label) < 0.30:
                    conflicts.append(
                        f"Label text '{ocr_label}' conflicts with barcode record '{barcode_product.display_name}'."
                    )
            if ocr_evidence.variants and barcode_product.name:
                rec_lower = f"{barcode_product.name} {barcode_product.quantity}".lower()
                if any(v.lower() not in rec_lower for v in ocr_evidence.variants):
                    # Only flag if the record names a different known variant
                    other_vars = {"masala", "classic", "dark", "milk", "spicy", "chocolate", "vanilla", "strawberry", "cheese"}
                    if any(ov in rec_lower for ov in other_vars if ov not in {v.lower() for v in ocr_evidence.variants}):
                        conflicts.append(
                            f"Label variant ({', '.join(ocr_evidence.variants)}) conflicts with barcode record '{barcode_product.display_name}'."
                        )

            if barcode_saved_from:
                limitations.append(
                    f"The product database could not be reached, so a copy of its record saved on "
                    f"{barcode_saved_from:%Y-%m-%d} was used."
                )

            if conflicts:
                limitations.extend(conflicts)
                targeted = _targeted_requests_for(
                    state=IdentityState.AMBIGUOUS,
                    has_images=bool(images),
                    barcodes=physical_barcodes,
                    ocr_evidence=ocr_evidence,
                    images=images,
                    conflicts=conflicts,
                )
                return IdentityDecision(
                    state=IdentityState.AMBIGUOUS,
                    product=barcode_product,
                    method="barcode",
                    confidence=AMBIGUOUS_CONFIDENCE_CAP,
                    guess_label=guess_label or barcode_product.display_name,
                    query=search_query,
                    reasons=("Physical barcode matched a record, but package evidence conflicts with it.",),
                    conflicts=tuple(conflicts),
                    limitations=tuple(dict.fromkeys(limitations)),
                    candidates=(CandidateMatch(barcode=barcode_product.barcode, name=barcode_product.display_name or barcode_product.barcode, similarity=1.0),),
                    needs_confirmation=True,
                    targeted_requests=tuple(targeted),
                    alert_level=AlertLevel.NEEDS_ATTENTION,
                    saved_copy_from=barcode_saved_from,
                )

            reasons.append(f"Physical barcode {barcode_product.barcode} matched product database record.")
            targeted = _targeted_requests_for(
                state=IdentityState.CONFIRMED,
                has_images=bool(images),
                barcodes=physical_barcodes,
                ocr_evidence=ocr_evidence,
                images=images,
                conflicts=[],
            )
            alert = AlertLevel.NEEDS_ATTENTION if targeted else AlertLevel.SUCCESS
            return IdentityDecision(
                state=IdentityState.CONFIRMED,
                product=barcode_product,
                method="barcode",
                confidence=BARCODE_CONFIDENCE,
                guess_label=barcode_product.display_name,
                query=search_query,
                reasons=tuple(reasons),
                limitations=tuple(dict.fromkeys(limitations)),
                needs_confirmation=False,
                targeted_requests=tuple(targeted),
                alert_level=alert,
                saved_copy_from=barcode_saved_from,
            )

        if physical_barcodes and not barcode_lookup_failed:
            limitations.append(f"Barcode {', '.join(physical_barcodes)} was not found in the product database.")
            reasons.append("Valid GTIN barcode was decoded, but no matching database record exists.")

        # 2. Evaluate name/vision search candidates (never CONFIRMED without a physical barcode)
        ranked = [(p, sim) for p, sim in rank_products(search_products, search_query) if sim >= MIN_SEARCH_SIMILARITY] if search_query else []
        if ranked:
            best_product, sim = ranked[0]
            candidates = tuple(
                CandidateMatch(barcode=p.barcode, name=p.display_name or p.barcode, similarity=round(s, 2))
                for p, s in ranked[:3]
            )
            ambiguous = (len(ranked) > 1 and (sim - ranked[1][1] < AMBIGUITY_MARGIN)) or mixed.is_ambiguous
            raw_conf = round(search_base_confidence * sim, 2)
            if ambiguous:
                conf = min(raw_conf, AMBIGUOUS_CONFIDENCE_CAP)
                state = IdentityState.AMBIGUOUS
                if not mixed.is_ambiguous:
                    limitations.append(
                        f"Several products match '{search_query}' about equally well ("
                        + ", ".join(c.name for c in candidates)
                        + "). Choose yours or scan the barcode; until then the product database is not treated as reliable."
                    )
                reasons.append("Multiple plausible product matches or ambiguous image associations remain.")
            else:
                conf = min(raw_conf, PROBABLE_CONFIDENCE_CAP)
                state = IdentityState.PROBABLE
                reasons.append(
                    f"Name/visual match '{best_product.display_name}' is a probable match only (no physical barcode confirmation)."
                )
                limitations.append(
                    f"'{best_product.display_name}' was matched by {search_method.replace('_', ' ')} without a confirmed barcode; verify the package label."
                )

            targeted = _targeted_requests_for(
                state=state,
                has_images=bool(images),
                barcodes=physical_barcodes,
                ocr_evidence=ocr_evidence,
                images=images,
                conflicts=conflicts,
            )
            return IdentityDecision(
                state=state,
                product=best_product,
                method=search_method or "name_search",
                confidence=conf,
                guess_label=guess_label or best_product.display_name,
                query=search_query,
                reasons=tuple(reasons),
                conflicts=tuple(conflicts),
                limitations=tuple(dict.fromkeys(limitations)),
                candidates=candidates,
                needs_confirmation=(state == IdentityState.AMBIGUOUS),
                targeted_requests=tuple(targeted),
                alert_level=AlertLevel.NEEDS_ATTENTION,
            )

        if search_query and not search_failed_msg:
            limitations.append(f"No product database entry matched '{search_query}'.")

        targeted = _targeted_requests_for(
            state=IdentityState.UNIDENTIFIED,
            has_images=bool(images),
            barcodes=physical_barcodes,
            ocr_evidence=ocr_evidence,
            images=images,
            conflicts=conflicts,
        )
        has_any_ocr = bool(ocr_evidence.combined_ingredients_text.strip())
        final_state = IdentityState.AMBIGUOUS if mixed.is_ambiguous else IdentityState.UNIDENTIFIED
        alert = AlertLevel.NEEDS_ATTENTION if (has_any_ocr or mixed.is_ambiguous) else AlertLevel.BLOCKED
        return IdentityDecision(
            state=final_state,
            product=None,
            method="",
            confidence=0.0,
            guess_label=guess_label,
            query=search_query,
            reasons=tuple(reasons or mixed.reasons or ("Product identity could not be confirmed.",)),
            conflicts=tuple(conflicts),
            limitations=tuple(dict.fromkeys(limitations)),
            needs_confirmation=mixed.is_ambiguous,
            targeted_requests=tuple(targeted),
            alert_level=alert,
            detected_products=mixed.detected_products,
        )


class EvidenceAggregator:
    """Aggregates multi-image OCR, Contains/May-contain declarations, and verified product DB evidence."""

    def aggregate(
        self,
        *,
        analysis_id: str,
        ocr_evidence: MergedOcrEvidence,
        identity: IdentityDecision,
        now: datetime,
    ) -> tuple[list[EvidenceSource], list[str]]:
        sources: list[EvidenceSource] = []
        notes: list[str] = []

        # 1. Retain distinct useful OCR panel observations with provenance (deduplicated)
        seen_panels: set[str] = set()
        for obs in ocr_evidence.observations:
            if not obs.available:
                continue
            has_ing = bool(obs.ingredients_text.strip()) and obs.panel_role == PanelRole.INGREDIENTS_PANEL.value
            has_cc_only = (not has_ing) and bool(obs.may_contain_text.strip())
            if not has_ing and not has_cc_only:
                continue
            if has_ing:
                norm_panel = " ".join(obs.ingredients_text.strip().lower().split())
                if norm_panel in seen_panels:
                    continue
                seen_panels.add(norm_panel)
            auth = AuthorityState.VERIFIED.value if obs.confidence >= MIN_SOURCE_CONFIDENCE else AuthorityState.CANDIDATE.value
            sources.append(
                EvidenceSource(
                    id=f"label:{obs.image_id or obs.image_index}",
                    type=SourceType.label_ocr,
                    name=f"Package label photo {obs.image_index + 1}",
                    ingredients_text=obs.ingredients_text if has_ing else None,
                    cross_contact_text=obs.may_contain_text or None,
                    complete=has_ing and obs.found_heading and not obs.cropped_or_incomplete,
                    confidence=obs.confidence,
                    reference=f"label photo {obs.image_index + 1}",
                    verification="label",
                    as_of=now,
                    note=f"contains={obs.contains_text}" if obs.contains_text else "",
                    authority_status=auth,
                    panel_role=obs.panel_role,
                    extraction_method="tesseract_ocr",
                    extraction_version="1.0",
                    analysis_id=analysis_id,
                    image_id=obs.image_id,
                )
            )
            if has_ing and not obs.found_heading:
                notes.append(
                    f"Photo {obs.image_index + 1}: no 'Ingredients' heading was found; the text read may not be the full ingredient list."
                )
            if "discarded unreadable OCR fragment" in getattr(obs, "ocr_artifacts_cleaned", ()):
                notes.append(
                    f"Photo {obs.image_index + 1}: some unreadable symbols or text fragments were present; verify the physical label."
                )

        # 2. Separate Contains declarations as distinct allergen-declaration evidence
        for img_id, contains_txt in ocr_evidence.contains_declarations:
            if contains_txt.strip():
                sources.append(
                    EvidenceSource(
                        id=f"contains:{img_id}",
                        type=SourceType.label_ocr,
                        name="Package 'Contains' allergen declaration",
                        ingredients_text=contains_txt,
                        complete=False,
                        confidence=max(0.65, ocr_evidence.primary_confidence),
                        reference=f"Contains declaration ({img_id})",
                        verification="label",
                        as_of=now,
                        authority_status=AuthorityState.VERIFIED.value,
                        panel_role=PanelRole.ALLERGEN_DECLARATION.value,
                        extraction_method="tesseract_ocr",
                        extraction_version="1.0",
                        analysis_id=analysis_id,
                        image_id=img_id,
                    )
                )

        # 3. CONFIRMED identity authorizes full product DB evidence; unambiguous PROBABLE >= MIN_IDENTITY_CONFIDENCE
        #    may surface PRESENT allergens with complete=False (never establishing NOT_LISTED).
        p = identity.product
        if p is not None and identity.authorizes_verified_product_db:
            src = OpenFoodFactsAdapter.to_evidence(p)
            if src is not None:
                if identity.saved_copy_from:
                    src.reference += f" (saved copy from {identity.saved_copy_from:%Y-%m-%d})"
                sources.append(src)
                notes.append("Product database entries are community-maintained and may not match the current recipe.")
            else:
                notes.append("The product database entry has no ingredient information.")
        elif p is not None and identity.state == IdentityState.PROBABLE and identity.confidence >= MIN_IDENTITY_CONFIDENCE:
            src = OpenFoodFactsAdapter.to_evidence(p)
            if src is not None:
                src.complete = False
                sources.append(src)
                notes.append("Product database entries are community-maintained and may not match the current recipe.")
        elif p is not None and identity.state in (IdentityState.PROBABLE, IdentityState.AMBIGUOUS):
            # Preserve existing safety rule: uncertain identity (confidence < MIN_IDENTITY_CONFIDENCE)
            # is NOT treated as verified product-specific evidence.
            notes.append(
                f"Product '{p.display_name}' was not confirmed ({identity.state.value}), so its database ingredients were not used as verified evidence."
            )

        return sources, notes
