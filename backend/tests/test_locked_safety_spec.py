"""Adversarial safety-spec tests covering OCR panel roles, low-confidence OCR,
semantic candidate gating, freshness/stale source blocking, conflict preservation,
near-duplicate perceptual hashing, and AI explanation outcome isolation.
"""

from __future__ import annotations

import io
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageDraw

from app.core.llm import llm_service
from app.engine.assess import assess
from app.engine.explain import add_explanation
from app.engine.types import (
    AllergyProfile,
    AnalysisContext,
    EvidenceSource,
    Outcome,
    PanelRole,
    SourceType,
)
from app.evaluation.seed_kb import build_kb
from app.packaged.identity import EvidenceAggregator, IdentityDecision, IdentityState
from app.packaged.images import deduplicate_loaded_images, load_image
from app.packaged.ocr import OcrObservation, classify_ocr_panel, merge_ocr_observations


def test_front_of_pack_text_cannot_become_ingredients_or_absence():
    role = classify_ocr_panel(
        "ACME\nMILK CHOCOLATE\n100 g",
        found_heading=False,
        has_contains=False,
        has_may_contain=False,
    )
    assert role == PanelRole.FRONT_OF_PACK

    obs = OcrObservation(
        image_id="img_0_front",
        image_index=0,
        raw_text="ACME\nMILK CHOCOLATE\n100 g",
        confidence=0.92,
        available=True,
        brand="ACME",
        product_name="MILK CHOCOLATE",
        ingredients_text="",  # front-of-pack never populates ingredients_text
        found_heading=False,
        cropped_or_incomplete=True,
        panel_role=role.value,
    )
    merged = merge_ocr_observations([obs])
    sources, _ = EvidenceAggregator().aggregate(
        analysis_id="scan-front-only",
        ocr_evidence=merged,
        identity=IdentityDecision(state=IdentityState.UNIDENTIFIED),
        now=datetime.now(timezone.utc),
    )
    assert sources == []

    kb = build_kb()
    res = assess(kb, sources, AllergyProfile(allergen_codes={"milk"}), AnalysisContext())
    assert res.overall_outcome == Outcome.UNKNOWN


def test_ingredients_panel_contains_and_may_contain_outcomes():
    kb = build_kb()
    now = datetime.now(timezone.utc)
    obs_back = OcrObservation(
        image_id="img_1_back",
        image_index=1,
        raw_text="Ingredients: sugar, cocoa butter, milk powder\nContains: Milk\nMay contain: Peanuts",
        confidence=0.91,
        available=True,
        ingredients_text="sugar, cocoa butter, milk powder",
        contains_text="Milk",
        may_contain_text="Peanuts",
        found_heading=True,
        cropped_or_incomplete=False,
        panel_role=PanelRole.INGREDIENTS_PANEL.value,
    )
    merged = merge_ocr_observations([obs_back])
    sources, _ = EvidenceAggregator().aggregate(
        analysis_id="scan-panels",
        ocr_evidence=merged,
        identity=IdentityDecision(state=IdentityState.UNIDENTIFIED),
        now=now,
    )
    res = assess(kb, sources, AllergyProfile(allergen_codes={"milk", "peanuts", "soy"}), AnalysisContext())
    by_code = {a.code: a.outcome for a in res.your_allergens}
    assert by_code["milk"] == Outcome.PRESENT
    assert by_code["peanuts"] == Outcome.POSSIBLE_CROSS_CONTACT
    assert by_code["soy"] == Outcome.NOT_LISTED_IN_VERIFIED_RECORDS


def test_low_confidence_ocr_cannot_establish_present_or_absence():
    kb = build_kb()
    src = EvidenceSource(
        id="label:low",
        type=SourceType.label_ocr,
        name="Blurry label",
        ingredients_text="milk powder, sugar",
        complete=True,
        confidence=0.35,  # below MIN_SOURCE_CONFIDENCE (0.6)
        panel_role=PanelRole.INGREDIENTS_PANEL.value,
    )
    res = assess(kb, [src], AllergyProfile(allergen_codes={"milk", "soy"}), AnalysisContext())
    by_code = {a.code: a.outcome for a in res.your_allergens}
    assert by_code["milk"] == Outcome.UNKNOWN
    assert by_code["soy"] == Outcome.UNKNOWN


def test_semantic_candidate_never_establishes_present_and_blocks_absence():
    kb = build_kb()
    src = EvidenceSource(
        id="label:sem",
        type=SourceType.label_manual,
        name="Label",
        ingredients_text="sugar, bovine lactoprotein",
        complete=True,
        confidence=1.0,
    )
    res = assess(kb, [src], AllergyProfile(allergen_codes={"milk", "soy"}), AnalysisContext())
    by_code = {a.code: a.outcome for a in res.your_allergens}
    assert by_code["milk"] == Outcome.UNKNOWN
    assert by_code["soy"] == Outcome.UNKNOWN


def test_stale_or_missing_date_product_db_blocks_not_listed():
    kb = build_kb()
    now = datetime.now(timezone.utc)
    stale_src = EvidenceSource(
        id="off:stale",
        type=SourceType.product_database,
        name="Old DB entry",
        ingredients_text="rice, sugar, salt",
        complete=True,
        confidence=0.95,
        as_of=now - timedelta(days=2000),
        max_age_days=1095,
    )
    unknown_date_src = EvidenceSource(
        id="off:nodate",
        type=SourceType.product_database,
        name="Undated DB entry",
        ingredients_text="rice, sugar, salt",
        complete=True,
        confidence=0.95,
        as_of=None,
        max_age_days=1095,
    )
    for src in (stale_src, unknown_date_src):
        res = assess(kb, [src], AllergyProfile(allergen_codes={"milk"}), AnalysisContext(identity_confidence=0.95))
        assert res.your_allergens[0].outcome == Outcome.UNKNOWN


def test_conflicting_authoritative_sources_detected():
    kb = build_kb()
    s1 = EvidenceSource(
        id="src1",
        type=SourceType.label_manual,
        name="Label 1",
        ingredients_text="wheat flour, sugar, milk powder",
        complete=True,
        confidence=1.0,
    )
    s2 = EvidenceSource(
        id="src2",
        type=SourceType.manufacturer,
        name="Manufacturer",
        ingredients_text="rice flour, tapioca starch, salt",
        complete=True,
        confidence=1.0,
        as_of=datetime.now(timezone.utc),
    )
    res = assess(kb, [s1, s2], AllergyProfile(allergen_codes={"milk", "soy"}), AnalysisContext(identity_confidence=0.95))
    assert len(res.conflicts) >= 1
    by_code = {a.code: a.outcome for a in res.your_allergens}
    assert by_code["milk"] == Outcome.PRESENT
    assert by_code["soy"] == Outcome.UNKNOWN


def test_near_duplicate_perceptual_hash_deduplication():
    def _striped(noise_pixel: tuple[int, int, int]) -> bytes:
        im = Image.new("RGB", (400, 400), color=(255, 255, 255))
        dr = ImageDraw.Draw(im)
        for x in range(20, 380, 20):
            dr.rectangle([x, 40, x + 8, 360], fill=(20, 20, 20))
        im.putpixel((0, 0), noise_pixel)
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        return buf.getvalue()

    img1 = load_image(_striped((254, 254, 254)), max_bytes=5 * 1024 * 1024, index=0)
    img2 = load_image(_striped((250, 250, 250)), max_bytes=5 * 1024 * 1024, index=1)
    assert img1.sha256 != img2.sha256
    unique, notes = deduplicate_loaded_images([img1, img2])
    assert len(unique) == 1
    assert img2.is_duplicate is True
    assert any("near-duplicate" in n.lower() for n in notes)


def test_ai_explanation_cannot_flip_present_outcome(monkeypatch):
    kb = build_kb()
    src = EvidenceSource(
        id="src1",
        type=SourceType.label_manual,
        name="Label",
        ingredients_text="wheat flour, milk powder",
        complete=True,
        confidence=1.0,
    )
    res = assess(kb, [src], AllergyProfile(allergen_codes={"milk"}), AnalysisContext())
    assert res.overall_outcome == Outcome.PRESENT

    # AI tries to contradict the canonical PRESENT outcome
    monkeypatch.setattr(
        llm_service,
        "generate_explanation",
        lambda p, s: "Milk is Not listed in verified records for this item.",
    )
    out = add_explanation(res, use_llm=True)
    assert out.overall_outcome == Outcome.PRESENT
    assert out.explanation_source == "template"
    assert out.explanation_grounding["mode"] == "deterministic_template"
