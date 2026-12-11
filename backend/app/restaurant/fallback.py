"""Help for dishes without restaurant records: public-recipe candidates and questions for staff.

Public recipes describe how a dish is commonly made. They are passed to the engine as
`public_recipe` evidence (candidates only), are never saved, and never count as the restaurant's data.
"""

from __future__ import annotations

import json
import re

from pydantic import BaseModel, Field

from app.core.llm import llm_service
from app.engine.types import AnalysisResult, Outcome


class RecipeSource(BaseModel):
    title: str
    url: str


class RecipeCandidates(BaseModel):
    dish: str = Field(description="The dish the recipes are for.")
    ingredients: list[str] = Field(description="Ingredients that commonly appear in recipes for this dish, including sauces, oils, garnishes and stocks.")
    sources: list[RecipeSource] = Field(description="Recipe pages actually consulted (title and URL).")


def public_recipe_candidates(dish: str, context: str) -> RecipeCandidates | None:
    """Search public recipe pages for a dish (needs OPENROUTER_API_KEY). Returns None if unavailable."""
    out = llm_service.discover_public_recipe(dish, context)
    if out is None:
        return None
    cleaned = clean_candidate_ingredients(out.ingredients)
    if not cleaned:
        return None
    sources = [RecipeSource(title=s.title, url=s.url) for s in out.sources if s.url.startswith(("http://", "https://"))][:5]
    return RecipeCandidates(dish=out.dish, ingredients=cleaned, sources=sources)


# Common places each allergen hides in restaurant food, used to make staff questions concrete.
HIDDEN_SOURCES = {
    "milk": "butter, ghee, cream, cheese, yogurt or milk powder",
    "gluten": "wheat flour, breadcrumbs, batter, soy sauce, malt or thickened sauces",
    "eggs": "mayonnaise, egg wash, batter, aioli or fresh pasta",
    "peanuts": "peanut oil, satay sauce, peanut butter or crushed peanuts",
    "tree_nuts": "cashew or almond paste, pesto, praline or nut oils",
    "sesame": "sesame oil, tahini, sesame seeds or hummus",
    "soy": "soy sauce, tofu, miso, soy oil or soy lecithin",
    "fish": "fish sauce, anchovies, Worcestershire sauce or fish stock",
    "crustaceans": "shrimp paste, prawns, crab or shellfish stock",
    "molluscs": "oyster sauce, squid or mussels",
    "mustard": "mustard seeds, mustard oil, dressings or marinades",
    "celery": "celery, celery salt, stock or soup bases",
    "sulphites": "wine, vinegar, dried fruit or pickles",
    "lupin": "lupin flour in breads or batters",
}


_BAKED_OR_STRUCTURAL_DISH = re.compile(
    r"\b(croissant|bread|brioche|baguette|bun|roll|cake|pastry|muffin|biscuit|cookie|tart|pie|naan|roti|paratha|kulcha|pasta|noodle)\b",
    re.I,
)
_CORE_BAKING_INGREDIENTS = {"butter", "milk", "cream", "wheat", "wheat flour", "flour", "whole wheat", "ghee", "egg", "eggs"}


def _is_structural_finding(dish: str, evidence_items) -> bool:
    if _BAKED_OR_STRUCTURAL_DISH.search(dish):
        for ev in evidence_items or []:
            ing = (getattr(ev, "ingredient", "") or "").lower()
            if any(core in ing for core in _CORE_BAKING_INGREDIENTS):
                return True
    return False


def staff_questions(result: AnalysisResult, dish: str, registered: bool) -> list[str]:
    """Concise, prioritised checklist of questions for the customer to ask restaurant staff (max 5)."""
    dish = dish or "this dish"
    present_structural: list[str] = []
    present_modifiable: list[str] = []
    cross_contact: list[str] = []
    uncertain: list[tuple[str, str | None]] = []

    for a in result.your_allergens:
        lower = a.name.lower()
        if a.outcome == Outcome.PRESENT:
            if _is_structural_finding(dish, a.evidence):
                present_structural.append(lower)
            else:
                present_modifiable.append(lower)
        elif a.outcome == Outcome.POSSIBLE_CROSS_CONTACT:
            cross_contact.append(lower)
        elif a.outcome == Outcome.UNKNOWN:
            uncertain.append((lower, HIDDEN_SOURCES.get(a.code)))

    qs: list[str] = []
    if present_structural:
        names = ", ".join(present_structural)
        qs.append(
            f"{dish} contains {names} as core ingredients and typically cannot be modified. "
            f"Ask staff if a separate {names}-free item is available."
        )
    if present_modifiable:
        names = ", ".join(present_modifiable)
        qs.append(
            f"{dish} appears to contain {names}. Can it be prepared without it, and would anything else change?"
        )
    if cross_contact:
        names = ", ".join(cross_contact)
        qs.append(
            f"How do you prevent cross-contact with {names} for {dish} (shared ovens, fryers, surfaces, or utensils)?"
        )
    if uncertain:
        if len(uncertain) <= 2:
            for lower, hidden in uncertain:
                qs.append(
                    f"Does {dish} contain {lower}"
                    + (f" (for example {hidden})" if hidden else "")
                    + ", including in glazes, sauces, oils, or garnishes?"
                )
        else:
            names = ", ".join(u[0] for u in uncertain)
            qs.append(
                f"Ask staff to confirm the full ingredient list for {names}, including hidden sources in glazes, fillings, oils, or sauces."
            )
    if registered:
        qs.append("Confirm the recipe and any suppliers have not changed recently.")
    else:
        qs.append("Ask to see the allergen menu or ingredient list for this dish.")
    qs.append("Inform the kitchen about your allergies when the order is placed.")
    return qs[:5]


_INGREDIENT_TEXT = re.compile(r"^[a-z0-9][a-z0-9 ,'()&/%.+-]{0,79}$")
_NOT_AN_INGREDIENT = re.compile(r"https?://|www\.|\b(ignore|instruction|assistant|system|prompt|safe|allergen[- ]free)\b")


def clean_candidate_ingredients(items: list[str]) -> list[str]:
    """Public-recipe ingredients are untrusted text: keep short plain ingredient names only.

    Anything that looks like a link, an instruction or a safety claim is dropped. Kept items are still
    only candidates: they can raise a warning, never confirm or rule out an allergen."""
    out: list[str] = []
    for raw in items[:80]:
        t = " ".join(str(raw).lower().split())
        if _INGREDIENT_TEXT.match(t) and not _NOT_AN_INGREDIENT.search(t) and t not in out:
            out.append(t)
    return out[:60]
