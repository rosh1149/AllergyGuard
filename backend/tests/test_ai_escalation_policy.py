"""Tests for centralized AI escalation policy, diagnostics reason codes,
budget accounting, and Scenarios A-L safety invariants.
"""

from __future__ import annotations

from app.core.ai_policy import (
    AiReasonCode,
    evaluate_explanation_ai_need,
    evaluate_ocr_ai_need,
    remaining_openrouter_daily_budget,
)
from app.core.config import get_settings
from app.core.llm import llm_service
from app.engine.assess import assess
from app.engine.types import AllergyProfile, AnalysisContext, EvidenceSource, Outcome, SourceType
from app.evaluation.seed_kb import build_kb
from app.packaged.vision import should_escalate_to_vision


def test_scenario_a_clear_label_skips_ai(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "openrouter_api_key", "sk-or-v1-test")
    monkeypatch.setattr(s, "ocr_ai_confidence_threshold", 0.30)

    trig, code = evaluate_ocr_ai_need(
        ingredients_text="Milk, Sugar, Strawberry Pulp, Stabilizer.",
        ocr_confidence=0.92,
        found_heading=True,
        cropped_or_incomplete=False,
    )
    assert trig is False
    assert code == AiReasonCode.SUFFICIENT_LABEL_EVIDENCE

    esc = should_escalate_to_vision(
        has_images=True,
        use_vision=True,
        physical_barcodes=["5000159407236"],
        barcode_lookup_failed=False,
        barcode_product_found=True,
        barcode_product_complete=True,
    )
    assert esc.should_run is False


def test_scenario_b_corrupted_or_missing_heading_triggers_when_available(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "openrouter_api_key", "sk-or-v1-test")
    monkeypatch.setattr(s, "llm_provider", "openrouter")
    monkeypatch.setattr(s, "openrouter_enabled", True)
    monkeypatch.setattr(s, "openrouter_model", "openrouter/free")
    with llm_service._lock:
        llm_service._daily_count = 0

    trig, code = evaluate_ocr_ai_need(
        ingredients_text="M1lk, Sug@r",
        ocr_confidence=0.62,
        found_heading=False,
        cropped_or_incomplete=True,
    )
    assert trig is True
    assert code == AiReasonCode.INGREDIENT_HEADING_MISSING


def test_scenario_c_natural_flavour_retains_uncertainty():
    kb = build_kb()
    src = EvidenceSource(
        id="lbl",
        type=SourceType.label_manual,
        name="Label",
        ingredients_text="Milk, Water, Sugar, Strawberry Pulp, Stabilizer, Natural Flavour.",
        complete=True,
        confidence=0.95,
    )
    res = assess(kb, [src], AllergyProfile(allergen_codes={"milk", "gluten"}), AnalysisContext())
    outcomes = {a.code: a.outcome for a in res.your_allergens}
    assert outcomes["milk"] == Outcome.PRESENT
    assert outcomes["gluten"] == Outcome.UNKNOWN


def test_scenario_e_mixed_products_skips_ai():
    trig, code = evaluate_ocr_ai_need(
        ingredients_text="Milk, Sesame",
        ocr_confidence=0.80,
        found_heading=True,
        cropped_or_incomplete=False,
        mixed_products=True,
    )
    assert trig is False
    assert code == AiReasonCode.MIXED_PRODUCTS_REJECTED


def test_scenario_g_and_i_quota_exhausted_or_unavailable(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "openrouter_api_key", "")
    trig_no_key, code_no_key = evaluate_ocr_ai_need(
        ingredients_text="M1lk",
        ocr_confidence=0.20,
        found_heading=False,
        cropped_or_incomplete=True,
    )
    assert trig_no_key is False
    assert code_no_key == AiReasonCode.OPENROUTER_UNAVAILABLE

    monkeypatch.setattr(s, "openrouter_api_key", "sk-or-v1-test")
    monkeypatch.setattr(s, "openrouter_daily_limit", 1)
    import time as _t

    with llm_service._lock:
        llm_service._daily_date = _t.strftime("%Y-%m-%d", _t.gmtime())
        llm_service._daily_count = 1
    assert remaining_openrouter_daily_budget() == 0
    trig_exhausted, code_exhausted = evaluate_ocr_ai_need(
        ingredients_text="M1lk",
        ocr_confidence=0.20,
        found_heading=False,
        cropped_or_incomplete=True,
    )
    assert trig_exhausted is False
    assert code_exhausted == AiReasonCode.AI_BUDGET_EXHAUSTED
    with llm_service._lock:
        llm_service._daily_count = 0


def test_explanation_ai_disabled_by_default_for_low_latency():
    trig, code = evaluate_explanation_ai_need(allow_llm_explanation=False)
    assert trig is False
    assert code == AiReasonCode.DETERMINISTIC_FALLBACK_USED


def test_external_processing_permission_respected():
    trig, code = evaluate_ocr_ai_need(
        ingredients_text="M1lk",
        ocr_confidence=0.20,
        found_heading=False,
        cropped_or_incomplete=True,
        external_permitted=False,
    )
    assert trig is False
    assert code == AiReasonCode.EXTERNAL_PROCESSING_NOT_PERMITTED
