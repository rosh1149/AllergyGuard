"""Tests for OCR panel classification, provenance preservation, and perceptual image deduplication."""

from __future__ import annotations

import io
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from app.engine.assess import assess
from app.engine.types import AllergyProfile, AnalysisContext, EvidenceSource, Outcome, PanelRole, SourceType
from app.evaluation.seed_kb import build_kb
from app.packaged.images import deduplicate_loaded_images, load_image
from app.packaged.ocr import (
    OcrObservation,
    OcrResult,
    classify_ocr_panel,
    extract_ingredient_section,
    extract_structured_fields,
    merge_ocr_observations,
    run_ocr_with_provenance,
)
from app.packaged import ocr as ocr_mod


def _make_panel_bytes(
    *,
    bg: tuple[int, int, int] = (250, 248, 240),
    accent: tuple[int, int, int] = (20, 78, 63),
    stripe_y: int = 80,
    size: tuple[int, int] = (640, 480),
    fmt: str = "JPEG",
    quality: int = 92,
    brightness: float = 1.0,
) -> bytes:
    img = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(img)
    d.rectangle((20, stripe_y, size[0] - 20, stripe_y + 90), fill=accent)
    d.rectangle((30, stripe_y + 110, size[0] - 30, size[1] - 40), outline=(40, 40, 40), width=4)
    if brightness != 1.0:
        img = ImageEnhance.Brightness(img).enhance(brightness)
    buf = io.BytesIO()
    img.save(buf, format=fmt, quality=quality)
    return buf.getvalue()


# ---- Section 2: OCR panel classification (10 required cases) ----


def test_ocr_panel_classification_all_required_cases(monkeypatch):
    kb = build_kb()

    def _obs_from_text(text: str, conf: float = 0.92, idx: int = 0) -> OcrObservation:
        monkeypatch.setattr(ocr_mod, "run_ocr", lambda _img: OcrResult(text=text, confidence=conf, available=True))
        img = Image.new("RGB", (400, 300), (255, 255, 255))
        return run_ocr_with_provenance(img, image_id=f"img_{idx}", image_index=idx)

    # 1. Front label: MILK CHOCOLATE -> FRONT_OF_PACK, must NOT independently establish milk presence
    o_front = _obs_from_text("CHOCO DELIGHT\nMILK CHOCOLATE\n100g", idx=0)
    assert o_front.panel_role == PanelRole.FRONT_OF_PACK.value
    assert o_front.ingredients_text == ""
    assert o_front.raw_text != ""

    # 2. Ingredients panel -> INGREDIENTS_PANEL
    o_ing = _obs_from_text("Ingredients: Sugar, cocoa butter, milk solids.", idx=1)
    assert o_ing.panel_role == PanelRole.INGREDIENTS_PANEL.value
    assert "milk solids" in o_ing.ingredients_text.lower()

    # 3. Allergen declaration: Contains: Milk, Soy -> ALLERGEN_DECLARATION (separate from May contain)
    o_contains = _obs_from_text("Contains: Milk, Soy.", idx=2)
    assert o_contains.panel_role == PanelRole.ALLERGEN_DECLARATION.value
    assert o_contains.contains_text == "Milk, Soy"
    assert o_contains.may_contain_text == ""

    # 4. Cross-contact declaration: May contain: Peanuts -> ALLERGEN_DECLARATION (distinct may_contain_text)
    o_may = _obs_from_text("May contain: Peanuts.", idx=3)
    assert o_may.panel_role == PanelRole.ALLERGEN_DECLARATION.value
    assert o_may.may_contain_text == "Peanuts"
    assert o_may.contains_text == ""

    # 5. Nutrition panel mentioning milk as a nutrient -> NUTRITION_PANEL, never treated as ingredients
    o_nutr = _obs_from_text("Nutrition Facts\nPer 100g\nEnergy: 220 kcal\nProtein (from milk): 4g\nSodium: 50mg", idx=4)
    assert o_nutr.panel_role == PanelRole.NUTRITION_PANEL.value
    assert o_nutr.ingredients_text == ""

    # 6. Marketing text containing allergen names -> FRONT_OF_PACK / non-ingredient, never trusted ingredients
    o_mkt = _obs_from_text("Made with real roasted almonds & creamy milk taste!", idx=5)
    assert o_mkt.panel_role != PanelRole.INGREDIENTS_PANEL.value
    assert o_mkt.ingredients_text == ""

    # 7. Missing or unclear ingredient heading -> non-ingredient panel, cropped_or_incomplete=True
    o_no_head = _obs_from_text(
        "Line 1: sugar, salt, wheat flour\nLine 2: palm oil\nLine 3: spices\nLine 4: starch\n"
        "Line 5: yeast\nLine 6: vinegar\nLine 7: herbs\nLine 8: water\nLine 9: preservative",
        idx=6,
    )
    assert o_no_head.panel_role == PanelRole.UNKNOWN_REGION.value
    assert o_no_head.ingredients_text == ""
    assert o_no_head.cropped_or_incomplete is True

    # 8. Rotated, blurred, low-res, partially visible panels -> must not establish absence
    o_partial = _obs_from_text("...sugar, cocoa butter,", conf=0.45, idx=7)
    assert o_partial.cropped_or_incomplete is True
    assert o_partial.ingredients_text == ""
    res_partial = assess(
        kb,
        [EvidenceSource(id="p1", type=SourceType.label_ocr, name="Partial", ingredients_text=o_partial.ingredients_text, complete=False, confidence=0.45)],
        AllergyProfile(allergen_codes={"milk"}),
        AnalysisContext(),
    )
    assert res_partial.your_allergens[0].outcome == Outcome.UNKNOWN

    # 9. Multiple images (front + back + barcode/declaration) & 10. Duplicate OCR observations of same panel
    merged = merge_ocr_observations([o_front, o_ing, o_ing, o_contains, o_may])
    assert "milk solids" in merged.combined_ingredients_text.lower()
    assert merged.combined_ingredients_text.lower().count("milk solids") == 1  # duplicate panel deduplicated
    assert len(merged.contains_declarations) == 1 and "Milk, Soy" in merged.contains_declarations[0][1]
    assert len(merged.may_contain_declarations) == 1 and "Peanuts" in merged.may_contain_declarations[0][1]
    assert len(merged.observations) == 5  # full raw provenance preserved

    # Front label alone never makes milk PRESENT in assessment
    res_front_only = assess(
        kb,
        [EvidenceSource(id="f1", type=SourceType.label_ocr, name="Front only", ingredients_text=o_front.ingredients_text, complete=False, confidence=0.92)],
        AllergyProfile(allergen_codes={"milk"}),
        AnalysisContext(),
    )
    assert res_front_only.your_allergens[0].outcome == Outcome.UNKNOWN


# ---- Section 3: Perceptual image deduplication (6 required cases) ----


def test_perceptual_deduplication_preserves_distinct_variants_and_provenance():
    base_bytes = _make_panel_bytes(stripe_y=80, size=(640, 480), quality=92)
    # 1. Exact duplicate bytes
    exact_dup_bytes = bytes(base_bytes)
    # 2. Resized copy of the same image
    img_orig = Image.open(io.BytesIO(base_bytes))
    buf_resized = io.BytesIO()
    img_orig.resize((480, 360), Image.Resampling.LANCZOS).save(buf_resized, format="JPEG", quality=90)
    resized_bytes = buf_resized.getvalue()
    # 3. Compressed / brightness-adjusted copy
    compressed_bright_bytes = _make_panel_bytes(stripe_y=80, size=(640, 480), quality=65, brightness=1.08)
    # 4. Different panel (back vs front layout)
    back_bytes = _make_panel_bytes(bg=(240, 245, 250), accent=(180, 60, 40), stripe_y=260)
    # 5 & 6. Visually similar variant / different declaration (same stripe layout, slight color/badge shift)
    variant_bytes = _make_panel_bytes(stripe_y=80, accent=(22, 82, 65), size=(640, 480), quality=92)

    loaded = [
        load_image(b, max_bytes=10 * 1024 * 1024, index=i)
        for i, b in enumerate([base_bytes, exact_dup_bytes, resized_bytes, compressed_bright_bytes, back_bytes, variant_bytes])
    ]
    unique, notes = deduplicate_loaded_images(loaded)

    # Exact byte duplicate (index 1) MUST be skipped; SHA-256 preserved
    assert loaded[1].is_duplicate is True
    assert loaded[1].duplicate_of_index == 0
    assert loaded[0].sha256 == loaded[1].sha256

    # Resized (2) and compressed/bright (3) copies of the same frame are near-duplicates (hamming <= 2)
    assert loaded[2].is_duplicate is True
    assert loaded[2].near_duplicate_of_index == 0
    assert any("near-duplicate" in n.lower() for n in notes)

    # Distinct panel layout (index 4: back_bytes) MUST remain in `unique`
    unique_indices = {u.index for u in unique}
    assert 0 in unique_indices
    assert 4 in unique_indices
