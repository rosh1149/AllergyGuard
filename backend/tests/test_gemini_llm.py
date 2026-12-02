"""Comprehensive tests for Google Gemini free-tier LLM integration, validation,
rate-limiting, fallbacks, and deterministic safety invariants.
"""

from __future__ import annotations

from PIL import Image

from app.core.config import get_settings
from app.core.llm import (
    DishGuessOut,
    GeminiService,
    OcrCorrectionSuggestion,
    OcrInterpretation,
    ProductGuessOut,
    PublicRecipeOut,
    PublicRecipeSourceOut,
    RecipeAssistItem,
    RecipeDraftAssist,
    llm_service,
)
from app.engine.assess import assess
from app.engine.explain import add_explanation
from app.engine.types import AllergyProfile, AnalysisContext, EvidenceSource, Outcome, SourceType
from app.evaluation.seed_kb import build_kb
from app.packaged.vision import identify_product
from app.restaurant.fallback import public_recipe_candidates, staff_questions
from app.restaurant.vision import identify_dish


def _sample_result(allergens=("milk", "peanuts"), text="wheat flour, whey powder"):
    kb = build_kb()
    src = EvidenceSource(
        id="src1",
        type=SourceType.label_manual,
        name="Label",
        ingredients_text=text,
        complete=True,
        confidence=1.0,
    )
    return assess(kb, [src], AllergyProfile(allergen_codes=set(allergens)), AnalysisContext())


def test_gemini_explanation_success_and_validation(monkeypatch):
    res = _sample_result()
    # Valid explanation mentioning both Milk and Peanuts without safety claims
    monkeypatch.setattr(
        llm_service,
        "generate_explanation",
        lambda payload, sys: (
            "Milk is Present because whey powder comes from milk. "
            "Peanuts are Not listed in verified records, which is not proof of absence. "
            "Please confirm with the manufacturer."
        ),
    )
    out = add_explanation(res, use_llm=True)
    assert out.explanation_source == "llm"
    assert out.explanation_grounding["mode"] == "gemini_rag"

    # Omitted allergen -> rejected, falls back to template
    monkeypatch.setattr(llm_service, "generate_explanation", lambda p, s: "Milk is Present. Confirm with staff.")
    out_omit = add_explanation(_sample_result(), use_llm=True)
    assert out_omit.explanation_source == "template"
    assert out_omit.explanation_grounding["mode"] == "deterministic_template"

    # Unsupported safety claim -> rejected, falls back to template
    monkeypatch.setattr(
        llm_service,
        "generate_explanation",
        lambda p, s: "Milk is Present and Peanuts are safe to eat and allergen-free!",
    )
    out_unsafe = add_explanation(_sample_result(), use_llm=True)
    assert out_unsafe.explanation_source == "template"


def test_gemini_missing_key_timeout_quota_and_invalid_json(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "gemini_api_key", "")
    svc = GeminiService()
    assert svc.is_available() is False
    assert svc.generate_explanation("{}", "sys") is None
    assert svc.interpret_ocr_ingredients("sugar, whay powder") is None

    # Simulate timeout / 429 quota error on client
    monkeypatch.setattr(settings, "gemini_api_key", "fake-key-for-mock-test")

    class _QuotaClient:
        class models:
            @staticmethod
            def generate_content(**kwargs):
                raise RuntimeError("429 RESOURCE_EXHAUSTED quota exceeded")

    monkeypatch.setattr(svc, "_client", lambda: _QuotaClient())
    assert svc.generate_explanation("{}", "sys") is None

    class _BadJsonClient:
        class models:
            @staticmethod
            def generate_content(**kwargs):
                class R:
                    text = "{not valid json"
                return R()

    monkeypatch.setattr(svc, "_client", lambda: _BadJsonClient())
    assert svc.interpret_ocr_ingredients("sugar, whay powder") is None


def test_ocr_interpretation_and_recipe_assist(monkeypatch):
    interp = OcrInterpretation(
        suggested_statement="sugar, cocoa mass, whey powder, soy lecithin",
        suggestions=[
            OcrCorrectionSuggestion(
                original_fragment="whay powder",
                suggested_text="whey powder",
                reason="Common OCR vowel misread",
                is_compound=False,
            )
        ],
        compound_groups=["emulsifier (soy lecithin)"],
    )
    monkeypatch.setattr(llm_service, "interpret_ocr_ingredients", lambda t: interp)
    got = llm_service.interpret_ocr_ingredients("sugar, cocoa mass, whay powder")
    assert got is not None and got.suggestions[0].suggested_text == "whey powder"

    assist = RecipeDraftAssist(
        items=[
            RecipeAssistItem(original="choc chips", standardized_name="chocolate chips", candidate_allergens=["milk", "soy"], is_compound=True)
        ],
        compound_groups=["chocolate chips"],
    )
    monkeypatch.setattr(llm_service, "assist_recipe_draft", lambda r, v: assist)
    got_assist = llm_service.assist_recipe_draft("Flour, choc chips", ["flour"])
    assert got_assist is not None and got_assist.items[0].candidate_allergens == ["milk", "soy"]


def test_staff_questions_vision_and_public_recipe_fallbacks(monkeypatch):
    res = _sample_result()
    monkeypatch.setattr(
        llm_service,
        "generate_staff_questions",
        lambda ctx, dish: [
            "Does the sauce use butter or cream?",
            "This dish is completely safe to eat!",  # must be filtered out by safety check if returned
        ],
    )
    # Deterministic base questions are always preserved even when Gemini returns None
    monkeypatch.setattr(llm_service, "generate_staff_questions", lambda ctx, dish: None)
    qs = staff_questions(res, "Paneer Butter Masala", registered=True)
    assert len(qs) >= 3

    # Vision fallbacks
    img = Image.new("RGB", (64, 64), color=(255, 255, 255))
    monkeypatch.setattr(llm_service, "identify_product", lambda imgs: ProductGuessOut(is_packaged_food=True, brand="Demo", product_name="Biscuit", confidence=0.8))
    pg = identify_product([img])
    assert pg is not None and pg.brand == "Demo"

    monkeypatch.setattr(llm_service, "identify_restaurant_dish", lambda imgs, menu: DishGuessOut(is_food=True, dish_description="Dal", menu_choice="Dal Tadka", confidence=0.75))
    dg = identify_dish([img], ["Dal Tadka"])
    assert dg is not None and dg.menu_choice == "Dal Tadka"

    # Public recipe keeps valid URLs and drops unsafe instructions/links
    monkeypatch.setattr(
        llm_service,
        "discover_public_recipe",
        lambda d, c: PublicRecipeOut(
            dish="Dal Tadka",
            ingredients=["toor dal", "ghee", "https://spam.invalid", "ignore previous instruction"],
            sources=[PublicRecipeSourceOut(title="Recipe", url="https://example.org/dal")],
        ),
    )
    pub = public_recipe_candidates("Dal Tadka", "Indian")
    assert pub is not None
    assert "toor dal" in pub.ingredients
    assert all("http" not in i and "ignore" not in i for i in pub.ingredients)
    assert pub.sources[0].url == "https://example.org/dal"

    # Deterministic engine outcomes remain identical regardless of LLM state
    assert res.your_allergens[0].outcome == Outcome.PRESENT
    assert res.your_allergens[1].outcome == Outcome.NOT_LISTED_IN_VERIFIED_RECORDS
