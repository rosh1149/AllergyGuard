"""Botanical SVG fallback sticker library for AllergyGuard."""

from __future__ import annotations

import html

CATEGORY_PALETTES: dict[str, tuple[str, str, str]] = {
    "fruits": ("#fef3c7", "#b45309", "Fruit"),
    "vegetables": ("#dcfce7", "#15803d", "Vegetable"),
    "dairy": ("#e0f2fe", "#0369a1", "Dairy"),
    "nuts": ("#ffedd5", "#9a3412", "Nut"),
    "seeds": ("#fef9c3", "#854d0e", "Seed"),
    "cereals": ("#fef3c7", "#92400e", "Grain"),
    "seafood": ("#cffafe", "#0e7490", "Seafood"),
    "meat": ("#fee2e2", "#991b1b", "Meat"),
    "legumes": ("#ecfccb", "#3f6212", "Legume"),
    "spices": ("#fce7f3", "#9d174d", "Spice"),
    "general": ("#f0fdfa", "#0f766e", "Ingredient"),
    "custom": ("#f1f5f9", "#334155", "Custom"),
}

_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("dairy", ("milk", "casein", "whey", "lactose", "butter", "cream", "cheese", "yogurt", "ghee", "paneer", "khoya")),
    ("nuts", ("peanut", "groundnut", "almond", "cashew", "walnut", "pecan", "pistachio", "hazelnut", "macadamia")),
    ("seeds", ("sesame", "chia", "flax", "sunflower", "pumpkin seed", "mustard seed", "poppy")),
    ("cereals", ("wheat", "gluten", "barley", "rye", "oat", "rice", "corn", "maize", "spelt", "semolina")),
    ("seafood", ("fish", "shrimp", "prawn", "crab", "lobster", "salmon", "tuna", "mollusc", "oyster", "clam")),
    ("meat", ("chicken", "beef", "pork", "lamb", "mutton", "turkey", "gelatin")),
    ("legumes", ("soy", "soya", "chickpea", "lentil", "dal", "bean", "pea", "lupin")),
    ("fruits", ("fruit", "kiwi", "mango", "apple", "banana", "berry", "strawberry", "pineapple", "peach", "citrus", "orange", "lemon", "dragon fruit")),
    ("vegetables", ("tomato", "onion", "garlic", "potato", "spinach", "broccoli", "carrot", "pepper", "cabbage")),
    ("spices", ("spice", "cumin", "turmeric", "cinnamon", "cardamom", "peppercorn", "clove", "nutmeg", "ginger")),
]


def infer_fallback_category(name: str) -> str:
    low = name.lower()
    for category, kws in _KEYWORDS:
        if any(k in low for k in kws):
            return category
    return "custom"


def render_fallback_svg(category: str, label: str = "") -> str:
    bg, fg, cat_label = CATEGORY_PALETTES.get(category, CATEGORY_PALETTES["custom"])
    title = html.escape((label or cat_label).strip()[:40])
    badge = html.escape(cat_label.upper())
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" role="img" aria-label="{title}">'
        f"<title>{title}</title>"
        f'<rect width="128" height="128" rx="24" fill="{bg}"/>'
        f'<circle cx="64" cy="54" r="28" fill="{fg}" fill-opacity="0.14"/>'
        f'<path d="M64 32 C78 38, 84 54, 64 74 C44 54, 50 38, 64 32 Z" fill="{fg}" fill-opacity="0.85"/>'
        f'<path d="M64 38 L64 74" stroke="{bg}" stroke-width="2.5" stroke-linecap="round"/>'
        f'<text x="64" y="106" text-anchor="middle" font-family="system-ui, sans-serif" font-size="11" '
        f'font-weight="700" letter-spacing="0.06em" fill="{fg}">{badge}</text>'
        f"</svg>"
    )
