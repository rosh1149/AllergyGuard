"""Hybrid Ingredient Named Entity Recognition (NER).

Combines syntactic/morphological pattern rules with KnowledgeBase lexicon and
ontology-relation lookup to extract structured entities with character offsets:
  - QUANTITY      : percentages, weights, threshold phrases ("12%", "less than 2%", "200 g")
  - ADDITIVE      : E-numbers / INS codes ("E322", "INS 471") and additive class terms
  - DERIVATIVE    : milk/soy/nut/gluten/egg derivatives ("sodium caseinate", "whey powder",
                    "hydrolyzed wheat protein", "soy protein isolate")
  - ALLERGEN_TERM : direct regulated allergen terms or declarations ("milk", "peanuts")
  - INGREDIENT    : general food ingredient spans

All offsets (`start`, `end`) reference the input `text` string directly.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.engine.knowledge import KnowledgeBase

_QUANTITY_RE = re.compile(
    r"(?:less\s+than|more\s+than|up\s+to|contains?\s+(?:less\s+than|2%\s+or\s+less\s+of)|under|approx\.?)?\s*"
    r"\b\d+(?:[.,]\d+)?\s*(?:%|percent\b|(?:g|kg|mg|ml|l|oz|lb)\b)",
    re.I,
)
_ADDITIVE_CODE_RE = re.compile(r"\b(?:e|ins)[\s\-]?(\d{3,4}[a-z]?)\b", re.I)
_DERIVATIVE_RE = re.compile(
    r"\b(?:"
    r"(?:sodium|calcium|potassium|magnesium)\s+caseinate|"
    r"casein(?:ate)?|whey(?:\s+(?:powder|protein(?:\s+(?:concentrate|isolate))?|solids))?|"
    r"lactose|lactalbumin|lactoglobulin|milk\s+(?:solids|fat|protein|powder)|butterfat|ghee|"
    r"soy(?:a|bean)?\s+(?:lecithin|protein(?:\s+(?:isolate|concentrate))?|flour|oil)|"
    r"textured\s+(?:soy|vegetable)\s+protein|"
    r"hydroly(?:z|s)ed\s+(?:wheat|soy|milk|corn|vegetable)\s+protein|"
    r"wheat\s+(?:gluten|starch|germ|bran|protein)|vital\s+wheat\s+gluten|semolina|spelt|kamut|"
    r"peanut\s+(?:flour|oil|butter|paste)|groundnut\s+(?:oil|paste)|"
    r"(?:almond|hazelnut|walnut|cashew|pecan|pistachio)\s+(?:flour|meal|paste|butter|milk)|"
    r"egg\s+(?:albumen|white|yolk|powder|lecithin)|ovalbumin|ovomucoid|lysozyme"
    r")\b",
    re.I,
)
_ADDITIVE_CLASS_RE = re.compile(
    r"\b(?:emulsifier|stabilizer|stabiliser|thickener|acidity\s+regulator|antioxidant|"
    r"preservative|raising\s+agent|leavening\s+agent|colour|colorant|flavouring|flavoring|"
    r"sweetener|humectant|anti[\s\-]?caking\s+agent)\b",
    re.I,
)
_DELIMITER_RE = re.compile(r"[,;\n]+")
_PAREN_SPLIT_RE = re.compile(r"[()\[\]{}]")


@dataclass(frozen=True)
class IngredientEntity:
    text: str
    normalized: str
    label: str  # INGREDIENT | ALLERGEN_TERM | ADDITIVE | DERIVATIVE | QUANTITY
    start: int
    end: int
    method: str  # pattern_rule | kb_lexicon | ontology_derivative
    confidence: float
    allergen_hint: str | None = None
    concept_slug: str | None = None
    foodon_id: str | None = None


@dataclass
class NerResult:
    source_text: str
    entities: list[IngredientEntity] = field(default_factory=list)
    counts_by_label: dict[str, int] = field(default_factory=dict)


def _overlaps(occupied: list[tuple[int, int]], start: int, end: int) -> bool:
    return any(not (end <= s or start >= e) for s, e in occupied)


def _infer_derivative_allergen(phrase: str) -> str | None:
    low = phrase.lower()
    if any(k in low for k in ("casein", "whey", "lact", "milk", "butterfat", "ghee")):
        return "milk"
    if any(k in low for k in ("soy", "soya")):
        return "soy"
    if any(k in low for k in ("wheat", "gluten", "semolina", "spelt", "kamut")):
        return "gluten"
    if any(k in low for k in ("peanut", "groundnut")):
        return "peanuts"
    if any(k in low for k in ("almond", "hazelnut", "walnut", "cashew", "pecan", "pistachio")):
        return "tree_nuts"
    if any(k in low for k in ("egg", "ovalbumin", "ovomucoid", "lysozyme")):
        return "eggs"
    return None


def extract_entities(text: str, kb: KnowledgeBase | None = None) -> NerResult:
    """Extract typed ingredient entities with exact character offsets."""
    if not text or not text.strip():
        return NerResult(source_text=text or "", entities=[], counts_by_label={})

    entities: list[IngredientEntity] = []
    occupied: list[tuple[int, int]] = []

    def add_entity(ent: IngredientEntity) -> None:
        if ent.start >= ent.end or _overlaps(occupied, ent.start, ent.end):
            return
        occupied.append((ent.start, ent.end))
        entities.append(ent)

    # 1. Quantities / percentages
    for m in _QUANTITY_RE.finditer(text):
        span = m.group(0).strip()
        add_entity(
            IngredientEntity(
                text=span,
                normalized=span.lower(),
                label="QUANTITY",
                start=m.start(),
                end=m.end(),
                method="pattern_rule",
                confidence=0.98,
            )
        )

    # 2. E-numbers / INS additive codes
    for m in _ADDITIVE_CODE_RE.finditer(text):
        span = m.group(0).strip()
        norm = f"e{m.group(1).lower()}"
        res = kb.resolve_item(norm) if kb is not None else None
        allergen_hint = None
        slug = None
        foodon_id = None
        if res and res.concepts:
            slug = res.concepts[0].slug
            foodon_id = kb.concepts[slug].foodon_id if kb and slug in kb.concepts else None
            codes = {t.allergen_code for t in res.terms} | {p.allergen_code for _, p in res.paths}
            allergen_hint = sorted(codes)[0] if codes else None
        add_entity(
            IngredientEntity(
                text=span,
                normalized=norm,
                label="ADDITIVE",
                start=m.start(),
                end=m.end(),
                method="pattern_rule",
                confidence=0.95,
                allergen_hint=allergen_hint,
                concept_slug=slug,
                foodon_id=foodon_id,
            )
        )

    # 3. Allergen-linked derivatives (milk/soy/nut/gluten/egg)
    for m in _DERIVATIVE_RE.finditer(text):
        span = m.group(0).strip()
        low = re.sub(r"\s+", " ", span.lower())
        res = kb.resolve_item(low) if kb is not None else None
        slug = res.concepts[0].slug if res and res.concepts else None
        foodon_id = kb.concepts[slug].foodon_id if kb and slug and slug in kb.concepts else None
        codes = ({t.allergen_code for t in res.terms} | {p.allergen_code for _, p in res.paths}) if res else set()
        inferred = _infer_derivative_allergen(low)
        hint = inferred if (inferred and (not codes or inferred in codes)) else (sorted(codes)[0] if codes else None)
        add_entity(
            IngredientEntity(
                text=span,
                normalized=low,
                label="DERIVATIVE",
                start=m.start(),
                end=m.end(),
                method="ontology_derivative" if res and res.paths else "pattern_rule",
                confidence=0.95 if res and res.status != "unresolved" else 0.90,
                allergen_hint=hint,
                concept_slug=slug,
                foodon_id=foodon_id,
            )
        )

    # 4. Additive functional class terms
    for m in _ADDITIVE_CLASS_RE.finditer(text):
        span = m.group(0).strip()
        add_entity(
            IngredientEntity(
                text=span,
                normalized=span.lower(),
                label="ADDITIVE",
                start=m.start(),
                end=m.end(),
                method="pattern_rule",
                confidence=0.92,
            )
        )

    # 5. Remaining comma/semicolon/bracket-delimited chunks -> ALLERGEN_TERM or INGREDIENT
    pos = 0
    for chunk_match in re.finditer(r"[^,;\n()\[\]{}]+", text):
        raw_chunk = chunk_match.group(0)
        lead_ws = len(raw_chunk) - len(raw_chunk.lstrip())
        trail_ws = len(raw_chunk) - len(raw_chunk.rstrip())
        start = chunk_match.start() + lead_ws
        end = chunk_match.end() - trail_ws
        if start >= end:
            continue
        span = text[start:end].strip(" .:-=°•·|")
        if not span or len(span) < 2:
            continue
        # Strip leading "ingredients:" / "contains:" prefix from span offset if present
        prefix_m = re.match(r"^(?:ingredients?|contains?|may\s+contain(?:\s+traces\s+of)?|allergens?)\s*[:\-]?\s*", span, re.I)
        if prefix_m:
            start += prefix_m.end()
            span = span[prefix_m.end() :].strip()
        if not span or not re.search(r"[a-zA-Z]{3,}|e\d{3,4}[a-z]?", span) or _overlaps(occupied, start, end):
            continue

        norm = re.sub(r"\s+", " ", span.lower())
        bullet_stripped = False
        m_bullet = re.match(r"^(?:[0-9]|z|l|i)\s+([a-z]{4,}.*)$", norm)
        if m_bullet:
            norm = m_bullet.group(1).strip()
            bullet_stripped = True
        from app.engine.normalize import apply_spelling
        norm = apply_spelling(norm)

        res = kb.resolve_item(norm) if kb is not None else None
        if res and res.status == "allergen_linked":
            definite_codes = {t.allergen_code for t in res.terms} | {
                p.allergen_code for _, p in res.paths if p.certainty == "definite"
            }
            slug = res.concepts[0].slug if res.concepts else None
            foodon_id = kb.concepts[slug].foodon_id if kb and slug and slug in kb.concepts else None
            label = "ALLERGEN_TERM" if (res.terms or any(len(p.nodes) <= 1 for _, p in res.paths)) else "DERIVATIVE"
            conf = 0.85 if bullet_stripped else (0.98 if res.terms else 0.92)
            add_entity(
                IngredientEntity(
                    text=span,
                    normalized=norm,
                    label=label,
                    start=start,
                    end=start + len(span),
                    method="kb_lexicon",
                    confidence=conf,
                    allergen_hint=", ".join(sorted(definite_codes)) if definite_codes else None,
                    concept_slug=slug,
                    foodon_id=foodon_id,
                )
            )
        elif res and res.status in ("possible_allergen", "ambiguous_source"):
            slug = res.concepts[0].slug if res.concepts else None
            foodon_id = kb.concepts[slug].foodon_id if kb and slug and slug in kb.concepts else None
            ctype = kb.concepts[slug].concept_type if kb and slug and slug in kb.concepts else ""
            label = "ADDITIVE" if ctype == "additive" else "AMBIGUOUS"
            add_entity(
                IngredientEntity(
                    text=span,
                    normalized=norm,
                    label=label,
                    start=start,
                    end=start + len(span),
                    method="kb_lexicon",
                    confidence=0.65,
                    allergen_hint=None,
                    concept_slug=slug,
                    foodon_id=foodon_id,
                )
            )
        else:
            slug = res.concepts[0].slug if res and res.concepts else None
            foodon_id = kb.concepts[slug].foodon_id if kb and slug and slug in kb.concepts else None
            add_entity(
                IngredientEntity(
                    text=span,
                    normalized=norm,
                    label="INGREDIENT",
                    start=start,
                    end=start + len(span),
                    method="kb_lexicon" if res and res.status != "unresolved" else "pattern_rule",
                    confidence=(0.85 if bullet_stripped else 0.98) if res and res.status != "unresolved" else 0.50,
                    concept_slug=slug,
                    foodon_id=foodon_id,
                )
            )
        pos = end

    entities.sort(key=lambda e: e.start)
    counts: dict[str, int] = {}
    for e in entities:
        counts[e.label] = counts.get(e.label, 0) + 1
    return NerResult(source_text=text, entities=entities, counts_by_label=counts)
