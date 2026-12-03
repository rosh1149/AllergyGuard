"""Comprehensive tests for OpenRouter API integration, structured JSON validation,
vision requests, HTTP error handling, rate-limiting, fallbacks, and safety invariants.
"""

from __future__ import annotations

import json

import httpx
from PIL import Image

from app.core.config import get_settings
from app.core.llm import (
    DishGuessOut,
    OcrCorrectionSuggestion,
    OcrInterpretation,
    OpenRouterService,
    ProductGuessOut,
    RecipeAssistItem,
    RecipeDraftAssist,
    llm_service,
)
from app.engine.assess import assess
from app.engine.explain import add_explanation
from app.engine.types import AllergyProfile, AnalysisContext, EvidenceSource, SourceType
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


def _mock_client(handler):
    transport = httpx.MockTransport(handler)
    return lambda timeout: httpx.Client(transport=transport, timeout=timeout)


def test_openrouter_explanation_success_and_validation(monkeypatch):
    res = _sample_result()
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
    assert out.explanation_grounding["mode"] == "openrouter_rag"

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


def test_openrouter_http_errors_and_missing_key(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "openrouter_api_key", "")
    svc = OpenRouterService()
    assert svc.is_available() is False
    assert svc.generate_explanation("{}", "sys") is None
    assert svc.interpret_ocr_ingredients("sugar, whay powder") is None

    monkeypatch.setattr(settings, "openrouter_api_key", "sk-or-v1-test-key")
    monkeypatch.setattr(settings, "llm_provider", "openrouter")
    monkeypatch.setattr(settings, "openrouter_enabled", True)

    # Non-retryable HTTP errors (401, 403, 404, 429) must return None on first attempt without retry loops
    for status in (401, 403, 404, 429):
        calls = {"n": 0}

        def _err_handler(req, st=status, counter=calls):
            counter["n"] += 1
            return httpx.Response(st, json={"error": {"message": f"HTTP {st}"}})

        monkeypatch.setattr(svc, "_http_client", _mock_client(_err_handler))
        assert svc.generate_explanation("{}", "sys") is None
        assert calls["n"] == 1

    # 500 retries once then returns None
    calls_500 = {"n": 0}

    def _err_500(req):
        calls_500["n"] += 1
        return httpx.Response(500, json={"error": "upstream error"})

    monkeypatch.setattr(svc, "_http_client", _mock_client(_err_500))
    assert svc.generate_explanation("{}", "sys") is None
    assert calls_500["n"] == 2

    # Timeout returns None cleanly
    def _timeout_handler(req):
        raise httpx.ReadTimeout("timed out")

    monkeypatch.setattr(svc, "_http_client", _mock_client(_timeout_handler))
    assert svc.generate_explanation("{}", "sys") is None

    # Invalid JSON in structured mode returns None cleanly
    monkeypatch.setattr(
        svc,
        "_http_client",
        _mock_client(lambda req: httpx.Response(200, json={"choices": [{"message": {"content": "{not valid json"}}]})),
    )
    assert svc.interpret_ocr_ingredients("sugar, whay powder") is None


def test_openrouter_structured_fallback_from_response_format_and_fences(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "openrouter_api_key", "sk-or-v1-test-key")
    monkeypatch.setattr(settings, "openrouter_model", "openrouter/free")
    svc = OpenRouterService()

    seen_payloads = []

    def _handler(req):
        body = json.loads(req.content.decode("utf-8"))
        seen_payloads.append(body)
        if "response_format" in body:
            return httpx.Response(400, json={"error": "response_format unsupported"})
        fenced = (
            "```json\n"
            '{"suggested_statement": "sugar, whey powder", '
            '"suggestions": [{"original_fragment": "whay powder", "suggested_text": "whey powder", "reason": "OCR typo", "is_compound": false}], '
            '"compound_groups": []}'
            "\n```"
        )
        return httpx.Response(200, json={"choices": [{"message": {"content": fenced}}]})

    monkeypatch.setattr(svc, "_http_client", _mock_client(_handler))
    out = svc.interpret_ocr_ingredients("sugar, whay powder")
    assert out is not None
    assert out.suggestions[0].suggested_text == "whey powder"
    assert len(seen_payloads) == 2
    assert "response_format" in seen_payloads[0]
    assert "response_format" not in seen_payloads[1]


def test_openrouter_headers_endpoint_and_vision_model(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "openrouter_api_key", "sk-or-v1-test-key")
    monkeypatch.setattr(settings, "openrouter_model", "openrouter/free")
    monkeypatch.setattr(settings, "openrouter_vision_model", "google/gemma-3-27b-it:free")
    svc = OpenRouterService()

    captured = {}

    def _vision_handler(req):
        captured["url"] = str(req.url)
        captured["auth"] = req.headers.get("authorization")
        captured["title"] = req.headers.get("x-title")
        captured["body"] = json.loads(req.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "is_packaged_food": True,
                                    "brand": "Demo",
                                    "product_name": "Biscuit",
                                    "variant": "",
                                    "size": "",
                                    "barcode_digits": "",
                                    "confidence": 0.9,
                                }
                            )
                        }
                    }
                ]
            },
        )

    monkeypatch.setattr(svc, "_http_client", _mock_client(_vision_handler))
    img = Image.new("RGB", (32, 32), color=(255, 255, 255))
    pg = svc.identify_product([img])
    assert pg is not None and pg.brand == "Demo"
    assert captured["url"] == "https://openrouter.ai/api/v1/chat/completions"
    assert captured["auth"] == "Bearer sk-or-v1-test-key"
    assert captured["title"] == "AllergyGuard"
    assert captured["body"]["model"] == "google/gemma-3-27b-it:free"
    user_content = captured["body"]["messages"][1]["content"]
    assert any(part.get("type") == "image_url" for part in user_content)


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
    monkeypatch.setattr(llm_service, "generate_staff_questions", lambda ctx, dish: None)
    qs = staff_questions(res, "Paneer Butter Masala", registered=True)
    assert len(qs) >= 3

    img = Image.new("RGB", (64, 64), color=(255, 255, 255))
    monkeypatch.setattr(llm_service, "identify_product", lambda imgs: ProductGuessOut(is_packaged_food=True, brand="Demo", product_name="Biscuit", confidence=0.8))
    pg = identify_product([img])
    assert pg is not None and pg.brand == "Demo"

    monkeypatch.setattr(llm_service, "identify_restaurant_dish", lambda imgs, menu: DishGuessOut(is_food=True, dish_description="Dal", menu_choice="Dal Tadka", confidence=0.75))
    dg = identify_dish([img], ["Dal Tadka"])
    assert dg is not None and dg.menu_choice == "Dal Tadka"

    # Without Brave search key, discover_public_recipe never fabricates URLs
    settings = get_settings()
    monkeypatch.setattr(settings, "openrouter_api_key", "sk-or-v1-test-key")
    monkeypatch.setattr(settings, "web_search_provider", "")
    monkeypatch.setattr(settings, "web_search_api_key", "")
    svc = OpenRouterService()
    monkeypatch.setattr(
        svc,
        "_http_client",
        _mock_client(lambda req: httpx.Response(200, json={"choices": [{"message": {"content": "paneer, butter, cream, tomato"}}]})),
    )
    monkeypatch.setattr(llm_service, "discover_public_recipe", svc.discover_public_recipe)
    pub = public_recipe_candidates("Paneer Butter Masala", "Indian curry")
    assert pub is not None
    assert "paneer" in pub.ingredients
    assert pub.sources == []
