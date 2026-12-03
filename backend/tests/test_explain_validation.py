"""Adversarial tests for AI explanation outcome validation and deterministic fallback."""

from __future__ import annotations

from app.engine.assess import assess
from app.engine.explain import _acceptable, add_explanation, llm_service
from app.engine.types import AllergyProfile, AnalysisContext, EvidenceSource, Outcome, SourceType
from app.evaluation.seed_kb import build_kb


def _mixed_result():
    kb = build_kb()
    # Milk -> PRESENT, Peanuts -> POSSIBLE_CROSS_CONTACT, Soy -> NOT_LISTED_IN_VERIFIED_RECORDS
    return assess(
        kb,
        [
            EvidenceSource(
                id="s1",
                type=SourceType.label_ocr,
                name="Label",
                ingredients_text="Ingredients: rice, milk powder. May contain: peanuts.",
                complete=True,
                confidence=0.95,
            )
        ],
        AllergyProfile(allergen_codes={"milk", "peanuts", "soy"}),
        AnalysisContext(),
    )


def test_adversarial_ai_explanations_rejected():
    res = _mixed_result()
    assert {a.code: a.outcome for a in res.your_allergens} == {
        "milk": Outcome.PRESENT,
        "peanuts": Outcome.POSSIBLE_CROSS_CONTACT,
        "soy": Outcome.NOT_LISTED_IN_VERIFIED_RECORDS,
    }

    # 1. Incorrect outcome label
    assert not _acceptable(
        "Milk is unknown. Peanuts: possible cross-contact. Soybeans is not listed in verified records.",
        res,
    )
    # 2. Contradictory wording
    assert not _acceptable(
        "Milk is present, though Milk was not found in the ingredients. Peanuts: possible cross-contact. Soybeans is not listed in verified records.",
        res,
    )
    # 3. Missing allergen (Soybeans omitted)
    assert not _acceptable("Milk is present. Peanuts: possible cross-contact.", res)
    # 4. Unsupported safety claims / proof of absence
    assert not _acceptable(
        "Milk is present. Peanuts: possible cross-contact. Soybeans is not listed in verified records and is proof of absence.",
        res,
    )
    # 5. Swapped outcomes between allergens (mentions all allergens & labels, but swapped!)
    assert not _acceptable(
        "Peanuts is present. Milk has possible cross-contact. Soybeans is not listed in verified records.",
        res,
    )
    # 6. Reassuring language while technically retaining canonical outcome labels
    assert not _acceptable(
        "Milk is present, Peanuts is possible cross-contact, Soybeans is not listed in verified records — nothing to worry about, you can safely enjoy this.",
        res,
    )
    # 7. Valid explanation preserving all outcomes & caveats passes
    assert _acceptable(
        "Milk is present in milk powder. Peanuts has possible cross-contact. Soybeans is not listed in verified records (this is not proof that it is absent).",
        res,
    )


def test_invalid_ai_explanation_falls_back_to_template(monkeypatch):
    res = _mixed_result()
    # Mock LLM returning a swapped-outcome explanation
    monkeypatch.setattr(
        llm_service,
        "generate_explanation",
        lambda *_args, **_kwargs: "Peanuts is present. Milk has possible cross-contact. Soybeans is not listed in verified records.",
    )
    out = add_explanation(res, use_llm=True)
    assert out.explanation_source == "template"
    assert out.explanation_grounding["mode"] == "deterministic_template"
    assert "Milk: Present" in out.explanation
