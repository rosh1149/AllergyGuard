"""Phase 1 regression tests:
- Mixed-product detection & prevention (3-product negative test, conflicting barcodes, ambiguous association)
- Same-product multi-photo acceptance (front/back/side)
- OCR section separation & artifact cleanup (Ingredients vs Contains vs May contain vs noise)
- NER & normalization fixes (Natural Flavour != gluten 100%, direct allergen vs derivative)
- Individual product accuracy (Soup Mix, Sesame Crackers, Strawberry Milk Drink)
- Knowledge base expansion (fruits, additives, Indian/regional terms, custom allergens)
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from app.engine.assess import assess
from app.engine.explain import add_explanation
from app.engine.ner import extract_entities
from app.engine.normalize import normalize_ingredients
from app.engine.types import (
    AllergyProfile,
    AnalysisContext,
    EvidenceSource,
    Outcome,
    PanelRole,
    SourceType,
)
from app.evaluation.seed_kb import build_kb
from app.packaged.identity import (
    AlertLevel,
    IdentityResolver,
    IdentityState,
    ImageIdentitySignal,
)
from app.packaged.images import deduplicate_loaded_images, load_image
from app.packaged.ocr import (
    OcrObservation,
    clean_ocr_artifacts,
    extract_ingredient_section,
    extract_structured_fields,
    merge_ocr_observations,
)
from app.packaged.off import OffProduct
from app.packaged.orchestrator import orchestrate_packaged_processing
from app.sources.open_food_facts import OpenFoodFactsAdapter

DATASET_DIR = Path(__file__).resolve().parents[2] / "test-dataset" / "food-products"


def _assess_label(kb, text: str, allergens: list[str], *, may_contain: str = "", custom: list[str] | None = None, ocr: bool = False):
    src = EvidenceSource(
        id="label:0",
        type=SourceType.label_ocr if ocr else SourceType.label_manual,
        name="Test Label",
        ingredients_text=text,
        cross_contact_text=may_contain or None,
        complete=True,
        confidence=0.92 if ocr else 1.0,
        as_of=datetime.now(timezone.utc),
    )
    res = assess(kb, [src], AllergyProfile(allergen_codes=set(allergens), custom_terms=custom or []), AnalysisContext())
    return add_explanation(res, use_llm=False)


# ---- 1. Mixed-product detection & prevention ----


def test_mixed_three_products_rejected_without_merging():
    signals = [
        ImageIdentitySignal(
            image_id="img_0",
            image_index=0,
            brand="SwadKitchen",
            product_name="Creamy Instant Soup Mix",
            ingredients_text="Corn Starch, Maltodextrin, Whey Powder, Milk Solids, Yeast Extract, Onion Powder, Garlic Powder, Salt, Flavour Enhancer",
            contains_text="Milk",
            panel_role=PanelRole.INGREDIENTS_PANEL.value,
        ),
        ImageIdentitySignal(
            image_id="img_1",
            image_index=1,
            brand="",
            product_name="Roasted Sesame Crackers",
            ingredients_text="Rice Flour, Sesame Seeds, Wheat Flour, Vegetable Oil, Salt, Sugar, Spices",
            contains_text="Sesame, Wheat",
            panel_role=PanelRole.INGREDIENTS_PANEL.value,
        ),
        ImageIdentitySignal(
            image_id="img_2",
            image_index=2,
            brand="Tara Dairy",
            product_name="Strawberry Milk Drink",
            ingredients_text="Milk, Water, Sugar, Strawberry Pulp, Stabilizer, Natural Flavour",
            contains_text="Milk",
            panel_role=PanelRole.INGREDIENTS_PANEL.value,
        ),
    ]
    decision = IdentityResolver().resolve(
        physical_barcodes=[],
        barcode_observations=[],
        barcode_product=None,
        barcode_saved_from=None,
        barcode_lookup_failed=False,
        barcode_failure_msg="",
        search_products=[],
        search_query="",
        search_method="",
        search_base_confidence=0.0,
        search_failed_msg="",
        ocr_evidence=merge_ocr_observations([]),
        vision_guess=None,
        user_product_name="",
        images=[],
        image_signals=signals,
    )
    assert decision.state == IdentityState.MIXED_PRODUCTS
    assert decision.alert_level == AlertLevel.BLOCKED
    assert decision.product is None
    assert len(decision.detected_products) == 3
    assert any("different products" in r.lower() or "incompatible" in r.lower() for r in decision.reasons)


def test_conflicting_barcodes_rejected_as_mixed():
    signals = [
        ImageIdentitySignal(image_id="img_0", image_index=0, barcodes=("5000159407236",)),
        ImageIdentitySignal(image_id="img_1", image_index=1, barcodes=("8901058852417",)),
    ]
    check = IdentityResolver.check_cross_image_consistency(signals)
    assert check.is_mixed is True
    assert any("5000159407236" in r and "8901058852417" in r for r in check.reasons)


def test_user_barcode_conflicting_with_photo_barcode_rejected():
    signals = [ImageIdentitySignal(image_id="img_0", image_index=0, barcodes=("5000159407236",))]
    check = IdentityResolver.check_cross_image_consistency(signals, user_barcode="8901058852417")
    assert check.is_mixed is True


def test_same_product_front_back_side_accepted():
    # Front (brand+name), Back (ingredients panel, no brand line), Side (barcode)
    signals = [
        ImageIdentitySignal(
            image_id="img_0",
            image_index=0,
            brand="Tara Dairy",
            product_name="Strawberry Milk Drink",
            variant="strawberry",
            panel_role=PanelRole.FRONT_OF_PACK.value,
        ),
        ImageIdentitySignal(
            image_id="img_1",
            image_index=1,
            ingredients_text="Milk, Water, Sugar, Strawberry Pulp, Stabilizer, Natural Flavour",
            contains_text="Milk",
            panel_role=PanelRole.INGREDIENTS_PANEL.value,
        ),
        ImageIdentitySignal(
            image_id="img_2",
            image_index=2,
            barcodes=("8901058852417",),
            panel_role=PanelRole.UNKNOWN_REGION.value,
        ),
    ]
    check = IdentityResolver.check_cross_image_consistency(signals)
    assert check.is_mixed is False
    assert check.is_ambiguous is False


def test_ambiguous_variant_mismatch_forces_ambiguous_state():
    signals = [
        ImageIdentitySignal(image_id="img_0", image_index=0, brand="Acme", product_name="Acme Biscuits", variant="milk"),
        ImageIdentitySignal(image_id="img_1", image_index=1, brand="Acme", product_name="Acme Biscuits", variant="dark"),
    ]
    decision = IdentityResolver().resolve(
        physical_barcodes=[],
        barcode_observations=[],
        barcode_product=None,
        barcode_saved_from=None,
        barcode_lookup_failed=False,
        barcode_failure_msg="",
        search_products=[],
        search_query="",
        search_method="",
        search_base_confidence=0.0,
        search_failed_msg="",
        ocr_evidence=merge_ocr_observations([]),
        vision_guess=None,
        user_product_name="",
        images=[],
        image_signals=signals,
    )
    assert decision.state == IdentityState.AMBIGUOUS
    assert decision.needs_confirmation is True


# ---- 2. OCR extraction, section separation & noise cleanup ----


def test_strawberry_milk_corrupted_ocr_section_separation():
    raw = (
        "Tara Dairy\n"
        "Strawberry Milk Drink\n"
        "Ingredients:\n"
        "Milk, Water, Sugar,\n"
        "Strawberry Pulp,\n"
        "Z Stabilizer,\n"
        "1 Natural Flavour.\n"
        "= Contains: Milk.\n"
        "° oa"
    )
    sec = extract_ingredient_section(raw)
    assert sec is not None
    assert sec.found_heading is True
    assert "Contains" not in sec.ingredients_text
    assert "° oa" not in sec.ingredients_text
    assert sec.ingredients_text == "Milk, Water, Sugar, Strawberry Pulp, Stabilizer, Natural Flavour"

    fields = extract_structured_fields(raw, found_heading=sec.found_heading)
    assert fields["brand"] == "Tara Dairy"
    assert fields["product_name"] == "Strawberry Milk Drink"
    assert fields["contains_text"] == "Milk"


def test_ocr_cleanup_preserves_enumbers():
    cleaned, _ = clean_ocr_artifacts("Sugar, E322, • E220, ° oa")
    assert "E322" in cleaned
    assert "E220" in cleaned
    assert "oa" not in cleaned


# ---- 3. NER, Normalization & Individual Product Accuracy ----


def test_natural_flavour_never_mapped_to_gluten_100_percent():
    kb = build_kb()
    text = "Milk, Water, Sugar, Strawberry Pulp, Stabilizer, Natural Flavour"
    ner = extract_entities(text, kb)
    nf = [e for e in ner.entities if "flavour" in e.normalized]
    assert len(nf) == 1
    assert nf[0].label == "AMBIGUOUS"
    assert nf[0].allergen_hint is None
    assert nf[0].confidence < 1.0

    # Direct allergen (Milk) should be ALLERGEN_TERM, not DERIVATIVE
    milk_ent = next(e for e in ner.entities if e.normalized == "milk")
    assert milk_ent.label == "ALLERGEN_TERM"
    assert milk_ent.allergen_hint == "milk"


def test_individual_three_products_accuracy():
    kb = build_kb()

    # Product A: SwadKitchen Creamy Instant Soup Mix
    soup = _assess_label(
        kb,
        "Corn Starch, Maltodextrin, Whey Powder, Milk Solids, Yeast Extract, Onion Powder, Garlic Powder, Salt, Flavour Enhancer",
        ["milk", "peanuts", "sesame"],
    )
    assert next(a for a in soup.your_allergens if a.code == "milk").outcome == Outcome.PRESENT
    assert next(a for a in soup.your_allergens if a.code == "peanuts").outcome == Outcome.NOT_LISTED_IN_VERIFIED_RECORDS

    # Product B: Roasted Sesame Crackers
    crackers = _assess_label(
        kb,
        "Rice Flour, Sesame Seeds, Wheat Flour, Vegetable Oil, Salt, Sugar, Spices",
        ["sesame", "wheat", "gluten", "mustard", "celery", "milk"],
    )
    assert next(a for a in crackers.your_allergens if a.code == "sesame").outcome == Outcome.PRESENT
    assert next(a for a in crackers.your_allergens if a.code == "wheat").outcome == Outcome.PRESENT
    assert next(a for a in crackers.your_allergens if a.code == "gluten").outcome == Outcome.PRESENT
    # Spices may contain mustard/celery -> UNKNOWN
    assert next(a for a in crackers.your_allergens if a.code == "mustard").outcome == Outcome.UNKNOWN
    assert next(a for a in crackers.your_allergens if a.code == "celery").outcome == Outcome.UNKNOWN
    assert next(a for a in crackers.your_allergens if a.code == "milk").outcome == Outcome.NOT_LISTED_IN_VERIFIED_RECORDS

    # Product C: Tara Dairy Strawberry Milk Drink
    drink = _assess_label(
        kb,
        "Milk, Water, Sugar, Strawberry Pulp, Stabilizer, Natural Flavour",
        ["milk", "gluten", "soy", "peanuts"],
        ocr=True,
    )
    assert next(a for a in drink.your_allergens if a.code == "milk").outcome == Outcome.PRESENT
    # Natural flavour is ambiguous/possible (milk/soy/wheat/gluten), never PRESENT for gluten
    assert next(a for a in drink.your_allergens if a.code == "gluten").outcome == Outcome.UNKNOWN
    assert next(a for a in drink.your_allergens if a.code == "soy").outcome == Outcome.UNKNOWN
    assert next(a for a in drink.your_allergens if a.code == "peanuts").outcome == Outcome.NOT_LISTED_IN_VERIFIED_RECORDS


def test_may_contain_and_unavailable_external_source():
    kb = build_kb()
    res = _assess_label(kb, "Rice Flour, Sugar, Salt", ["peanuts", "milk"], may_contain="May contain peanuts.")
    assert next(a for a in res.your_allergens if a.code == "peanuts").outcome == Outcome.POSSIBLE_CROSS_CONTACT
    assert next(a for a in res.your_allergens if a.code == "milk").outcome == Outcome.NOT_LISTED_IN_VERIFIED_RECORDS


def test_knowledge_base_expansion_and_custom_allergens():
    kb = build_kb()
    # Non-allergen fruit & spice concepts
    items = normalize_ingredients(kb, "strawberry pulp, mango puree, tamarind, fenugreek, pectin, carrageenan")
    by_orig = {i.original: i for i in items if i.counts}
    for key in ("strawberry pulp", "mango puree", "tamarind", "fenugreek", "pectin", "carrageenan"):
        assert by_orig[key].resolution is not None
        assert by_orig[key].resolution.status == "no_known_allergen", key

    # Hing (asafoetida) -> possible wheat/gluten
    hing_res = _assess_label(kb, "gram flour, hing, turmeric", ["wheat", "gluten"], custom=["tamarind"])
    assert next(a for a in hing_res.your_allergens if a.code == "wheat").outcome == Outcome.UNKNOWN

    # Custom allergen matching
    cust_res = _assess_label(kb, "sugar, tamarind, salt", [], custom=["tamarind"])
    assert cust_res.your_allergens[0].outcome == Outcome.PRESENT


def test_dataset_images_load_and_deduplicate():
    if not DATASET_DIR.exists():
        return
    soup_bytes = (DATASET_DIR / "05_creamy_instant_soup_mix.jpg").read_bytes()
    crackers_bytes = (DATASET_DIR / "06_roasted_sesame_crackers.jpg").read_bytes()
    drink_bytes = (DATASET_DIR / "07_strawberry_milk_drink.jpg").read_bytes()

    li0 = load_image(soup_bytes, 10 * 1024 * 1024, index=0)
    li1 = load_image(crackers_bytes, 10 * 1024 * 1024, index=1)
    li2 = load_image(drink_bytes, 10 * 1024 * 1024, index=2)
    li_dup = load_image(soup_bytes, 10 * 1024 * 1024, index=3)

    unique, notes = deduplicate_loaded_images([li0, li1, li2, li_dup])
    assert len(unique) == 3
    assert len(notes) == 1
