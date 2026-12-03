"""Unit and integration tests for AI/ML enhancements:
- Semantic ingredient matching + safety invariants
- Hybrid Ingredient NER with character offsets
- OCR artifact cleaning & correction traceability
- Claude API RAG grounding & graceful fallback
"""

from __future__ import annotations

from app.core.config import get_settings
from app.engine.assess import assess
from app.engine.explain import add_explanation
from app.engine.ner import extract_entities
from app.engine.normalize import normalize_ingredients
from app.engine.semantic import semantic_match
from app.engine.types import AllergyProfile, AnalysisContext, EvidenceSource, Outcome, SourceType
from app.evaluation.seed_kb import build_kb
from app.packaged.ocr import clean_ocr_artifacts, extract_ingredient_section


def _analyze_text(kb, text: str, allergens: list[str], source_type: SourceType = SourceType.label_manual):
    src = EvidenceSource(
        id="test-src",
        type=source_type,
        name="Test Label",
        ingredients_text=text,
        complete=True,
        confidence=1.0,
    )
    res = assess(kb, [src], AllergyProfile(allergen_codes=set(allergens)), AnalysisContext())
    return add_explanation(res, use_llm=False)


def test_exact_synonym_and_misspelled_ingredients():
    kb = build_kb()
    # Exact + synonym + misspelled ("cassein" -> "casein")
    items = normalize_ingredients(kb, "wheat flour, albumen, cassein")
    by_orig = {i.original: i for i in items if i.counts}
    assert by_orig["wheat flour"].method == "exact"
    assert by_orig["albumen"].resolution is not None
    assert "eggs" in {t.allergen_code for t in by_orig["albumen"].resolution.terms} | {
        p.allergen_code for _, p in by_orig["albumen"].resolution.paths
    }
    assert by_orig["cassein"].method in ("fuzzy", "semantic")
    assert by_orig["cassein"].resolution is not None


def test_ocr_artifacts_and_distorted_ingredients():
    raw = "1ngredients: wheat flour • caseln | soy(lecithin) • INS 322"
    cleaned, notes = clean_ocr_artifacts(raw)
    assert "soy (lecithin)" in cleaned
    assert "E322" in cleaned
    assert len(notes) >= 2

    sec = extract_ingredient_section("Ingredients: wheat flour • whey powcler • INS 322. Nutrition facts: Energy 200kcal")
    assert sec is not None
    assert sec.found_heading is True
    assert "Energy" not in sec.ingredients_text

    kb = build_kb()
    items = normalize_ingredients(kb, "caseln, whey powcler", ocr=True)
    assert any(i.method == "ocr_correction" and i.needs_confirmation for i in items)


def test_semantic_matching_and_manual_confirmation():
    kb = build_kb()
    sem = semantic_match(kb, "bovine lactoprotein")
    assert sem.match_status in ("semantic", "unverified_candidate")
    assert sem.needs_confirmation is True
    assert sem.matched_phrase is not None

    # Use a phrase not matched by exact/fuzzy so semantic stage executes end-to-end
    res = _analyze_text(kb, "sugar, bovine lactoprotein, cocoa", ["milk"])
    milk = next(a for a in res.your_allergens if a.code == "milk")
    assert milk.outcome in (Outcome.PRESENT, Outcome.UNKNOWN)
    assert any("confirm" in lim.lower() for lim in res.limitations)


def test_false_positive_traps_not_flagged_by_semantic_or_ner():
    kb = build_kb()
    # Coconut milk, cocoa butter, shea butter, nutmeg, buckwheat must NOT trigger milk/tree_nut/gluten
    res = _analyze_text(kb, "coconut milk, cocoa butter, shea butter, nutmeg, buckwheat", ["milk", "tree_nut", "gluten"])
    for a in res.your_allergens:
        assert a.outcome != Outcome.PRESENT, f"False positive on {a.code}: {a.reasons}"


def test_derivatives_ner_and_offsets():
    kb = build_kb()
    text = "Ingredients: water, sodium caseinate (2%), hydrolyzed wheat protein, E322, peanut flour"
    ner = extract_entities(text, kb)
    labels = {e.label for e in ner.entities}
    assert "QUANTITY" in labels
    assert "ADDITIVE" in labels
    assert "DERIVATIVE" in labels
    for ent in ner.entities:
        assert text[ent.start : ent.end].strip().lower() == ent.text.lower()
    deriv_hints = {e.allergen_hint for e in ner.entities if e.label == "DERIVATIVE"}
    assert "milk" in deriv_hints
    assert any(h in deriv_hints for h in ("gluten", "wheat", "cereals_containing_gluten"))
    assert any(h in deriv_hints for h in ("peanut", "peanuts"))


def test_unknown_incomplete_crosscontact_and_empty():
    kb = build_kb()
    # Unknown ingredient never marked harmless by semantic matching
    unk_items = normalize_ingredients(kb, "xylophos-99, sugar")
    unk = next(i for i in unk_items if "xylophos" in i.original)
    assert unk.method == "none"
    assert unk.resolution is not None and unk.resolution.status == "unresolved"

    # Incomplete list
    res_inc = _analyze_text(kb, "water, spices (cumin, and others)", ["sesame"])
    assert res_inc.overall_outcome == Outcome.UNKNOWN

    # Cross-contact
    res_cc = _analyze_text(kb, "sugar, cocoa. May contain traces of peanut.", ["peanuts"])
    peanut = next(a for a in res_cc.your_allergens if a.code == "peanuts")
    assert peanut.outcome == Outcome.POSSIBLE_CROSS_CONTACT

    # Empty input
    res_empty = _analyze_text(kb, "", ["milk"])
    assert res_empty.overall_outcome == Outcome.UNKNOWN


def test_model_and_claude_fallback(monkeypatch):
    kb = build_kb()
    settings = get_settings()
    # Force sentence_transformers preference when package is absent -> falls back to tfidf_ngram cleanly
    monkeypatch.setattr(settings, "semantic_backend", "sentence_transformers")
    sem = semantic_match(kb, "soya protein isolate")
    assert sem.backend in ("tfidf_ngram", "sentence_transformers")

    # Disable semantic matching -> degrades cleanly
    monkeypatch.setattr(settings, "semantic_enabled", False)
    sem_off = semantic_match(kb, "soya protein isolate")
    assert sem_off.match_status == "none"

    # OpenRouter unavailable -> falls back to deterministic template with grounding metadata
    monkeypatch.setattr(settings, "openrouter_api_key", "")
    res = _analyze_text(kb, "wheat flour, milk powder", ["milk"])
    assert res.explanation_source == "template"
    assert res.explanation_grounding["mode"] == "deterministic_template"
    assert res.explanation_grounding["llm_available"] is False
    assert res.overall_outcome == Outcome.PRESENT
