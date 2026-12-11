"""Multilingual localisation & restaurant result regression tests."""

from __future__ import annotations

from app.engine.explain import template_explanation
from app.engine.types import AllergenAssessment, AnalysisResult, EvidenceRef, Outcome, SourceType
from app.restaurant.fallback import staff_questions


def _croissant_result() -> AnalysisResult:
    return AnalysisResult(
        overall_outcome=Outcome.PRESENT,
        overall_label="Present",
        identity_label="Whole Wheat Croissant at Bombay Bakehouse",
        your_allergens=[
            AllergenAssessment(
                code="milk",
                name="Milk",
                outcome=Outcome.PRESENT,
                outcome_label="Present",
                reasons=["Contains butter"],
                evidence=[
                    EvidenceRef(
                        kind="presence",
                        ingredient="butter",
                        source_id="1",
                        source_type=SourceType.restaurant_verified,
                        source_name="Menu",
                    )
                ],
            ),
            AllergenAssessment(
                code="peanuts",
                name="Peanuts",
                outcome=Outcome.UNKNOWN,
                outcome_label="Unknown",
                reasons=["Not listed in verified records."],
                evidence=[],
            ),
        ],
        other_allergens=[],
        sources=[],
        conflicts=[],
        limitations=[],
        nonspecific_ingredients=[],
    )


def test_template_explanation_supports_en_mr_hi():
    res = _croissant_result()
    en_txt = template_explanation(res, lang="en")
    mr_txt = template_explanation(res, lang="mr")
    hi_txt = template_explanation(res, lang="hi")

    assert "Checked: Whole Wheat Croissant at Bombay Bakehouse." in en_txt
    assert "तपासलेले: Whole Wheat Croissant at Bombay Bakehouse." in mr_txt
    assert "तुमचे ॲलर्जी घटक:" in mr_txt
    assert "जांचा गया: Whole Wheat Croissant at Bombay Bakehouse." in hi_txt
    assert "आपके एलर्जी कारक:" in hi_txt


def test_croissant_staff_questions_concise_and_no_irrelevant_examples():
    res = _croissant_result()
    qs = staff_questions(res, "Whole Wheat Croissant", registered=True)
    assert len(qs) <= 5
    joined = " ".join(qs).lower()
    assert "anchovies" not in joined
    assert "worcestershire" not in joined
    assert "core ingredients" in joined
    assert "without milk" not in joined
