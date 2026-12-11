"""OCR of ingredient labels (Tesseract) and extraction of the ingredient statement."""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass

from PIL import Image

from app.core.config import get_settings
from app.engine.types import PanelRole
from app.packaged.images import prepare_for_ocr

log = logging.getLogger(__name__)

# Tesseract parallelises one page with OpenMP. When several photos are read at once those threads
# compete for the same cores: measured on 4 cores, two concurrent jobs took 38 s each instead of
# 1.1 s. One thread per Tesseract process lets the photo-job limit (one job per core) do the
# parallelism instead (docs/PERFORMANCE.md).
os.environ.setdefault("OMP_THREAD_LIMIT", "1")


@dataclass
class OcrResult:
    text: str
    confidence: float  # 0-1, mean word confidence
    available: bool = True


def run_ocr(img: Image.Image) -> OcrResult:
    try:
        import pytesseract
    except ImportError:
        return OcrResult("", 0.0, available=False)
    cmd = get_settings().tesseract_cmd
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
    try:
        data = pytesseract.image_to_data(
            prepare_for_ocr(img), config="--psm 6", output_type=pytesseract.Output.DICT
        )
    except (pytesseract.TesseractNotFoundError, pytesseract.TesseractError, OSError) as e:
        log.warning("OCR unavailable: %s", e)
        return OcrResult("", 0.0, available=False)

    lines: dict[tuple[int, int, int], list[str]] = {}
    confs: list[float] = []
    for i, word in enumerate(data["text"]):
        word = word.strip()
        conf = float(data["conf"][i])
        if not word or conf < 0:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        lines.setdefault(key, []).append(word)
        confs.append(conf)
    text = "\n".join(" ".join(ws) for _, ws in sorted(lines.items()))
    confidence = (sum(confs) / len(confs) / 100) if confs else 0.0
    return OcrResult(text, round(confidence, 3))


# Tolerates common OCR misreads of the first letter ("{NGREDIENTS", "lNGREDIENTS", "|ngredients").
_START = re.compile(r"(?:\b|(?<=[\s{(\[|]))[{(\[|il1]?(ngredients?|ngred[il1]ents?)\b\s*[:.;-]?|\bingr\.\s*", re.I)
# Things that follow the ingredient statement on a label (including allergen declarations so they
# are parsed into their own structured fields rather than leaking into ingredients_text).
_END = re.compile(
    r"(?:^|[\s.=•·|]+)(?:"
    r"contains\s*[:\-]|allergens?\s*[:\-]|allergen\s+(?:advice|information|declaration)\b\s*[:\-]?|"
    r"allergy\s+(?:advice|information)\b\s*[:\-]?|"
    r"may\s+contain(?:\s+traces\s+of)?\b|processed\s+in\s+a\s+facility\b|made\s+on\s+shared\s+equipment\b|"
    r"produced\s+in\s+a\s+factory\b|"
    r"nutrition(?:al)?\s+(?:information|facts|values?)\b|typical\s+values\b|per\s+100\s*g\b|energy\s*[:\d]|"
    r"storage\b|store\s+in\b|keep\s+(?:refrigerated|in\s+a)\b|best\s+before\b|use\s+by\b|net\s+(?:wt|weight)\b|"
    r"manufactured\s+by\b|distributed\s+by\b|produced\s+by\b|packed\s+by\b|marketed\s+by\b|serving\s+suggestion\b|"
    r"directions\b|preparation\b|cooking\s+instructions\b"
    r")",
    re.I,
)
_ALLERGY_ADVICE = re.compile(r"\ballergy\s+(advice|information)\s*[:\-]?", re.I)


@dataclass
class IngredientSection:
    ingredients_text: str
    found_heading: bool  # an "Ingredients" heading was found (the statement is likely complete)
    ocr_artifacts_cleaned: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.ocr_artifacts_cleaned is None:
            self.ocr_artifacts_cleaned = []


def _strip_ocr_fragment_noise(part: str, notes: list[str]) -> str:
    """Remove stray OCR symbol/bullet prefixes from a single ingredient chunk without altering real terms."""
    s = part.strip(" .=°•·|▪▫►◆■~_`^*")
    if not s:
        return ""
    # Strip leading stray single-character/digit OCR bullet (e.g. "Z Stabilizer", "1 Natural Flavour")
    m = re.match(r"^(?:[0-9]|z|l|i|\||=)\s+([a-zA-Z]{4,}.*)$", s, re.I)
    if m:
        s = m.group(1).strip()
        if "removed stray OCR bullet prefix" not in notes:
            notes.append("removed stray OCR bullet prefix")
    # Discard pure OCR noise (fewer than 3 consecutive alpha chars and not an E-number like E322/E220)
    if not re.search(r"[a-zA-Z]{3,}|\b[eE]\d{3,4}[a-zA-Z]?\b", s):
        if "discarded unreadable OCR fragment" not in notes:
            notes.append("discarded unreadable OCR fragment")
        return ""
    return s


def clean_ocr_artifacts(text: str) -> tuple[str, list[str]]:
    """Clean common label OCR layout/symbol artifacts while keeping original words traceable."""
    notes: list[str] = []
    cleaned = text
    # Bullet/pipe/degree/equals separators frequently misread from packaging bullets or borders
    if re.search(r"[•·▪▫►◆■|=°]", cleaned):
        cleaned = re.sub(r"\s*[•·▪▫►◆■]+\s*", ", ", cleaned)
        cleaned = re.sub(r"\s*[|=°]+\s*", " ", cleaned)
        notes.append("replaced OCR bullet/symbol separators")
    # Collapsed parenthesis spacing: "lecithin(soy)" -> "lecithin (soy)"
    if re.search(r"[a-zA-Z0-9]\(", cleaned):
        cleaned = re.sub(r"([a-zA-Z0-9])\(", r"\1 (", cleaned)
        notes.append("separated glued parentheses")
    # Broken slashes between alternatives: "milk / soy" or "milk/soy" -> "milk, soy"
    if re.search(r"\b[a-zA-Z]{2,}\s*/\s*[a-zA-Z]{2,}\b", cleaned):
        cleaned = re.sub(r"\s*/\s*", ", ", cleaned)
        notes.append("split slash-separated ingredients")
    # INS additive prefix (common on Indian/EU labels) -> E-number form alongside
    if re.search(r"\bins[\s\-]?(\d{3,4}[a-z]?)\b", cleaned, re.I):
        cleaned = re.sub(r"\bins[\s\-]?(\d{3,4}[a-z]?)\b", r"E\1", cleaned, flags=re.I)
        notes.append("normalized INS additive codes to E-numbers")
    # Clean per-comma fragment noise ("Z Stabilizer", "1 Natural Flavour", "° oa")
    parts = [_strip_ocr_fragment_noise(p, notes) for p in re.split(r"\s*,\s*", cleaned)]
    cleaned = ", ".join(p for p in parts if p)
    cleaned = re.sub(r",\s*,+", ", ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .:;")
    return cleaned, notes


def extract_ingredient_section(text: str) -> IngredientSection | None:
    """Pull the ingredient statement (and any allergy advice after it) out of full label text."""
    flat = re.sub(r"\s*\n\s*", " ", text).strip()
    flat = re.sub(r"(\w)- (\w)", r"\1\2", flat)  # re-join words hyphenated across lines
    if not flat:
        return None
    start = _START.search(flat)
    if start is None:
        cleaned, notes = clean_ocr_artifacts(flat)
        return IngredientSection(cleaned or flat, found_heading=False, ocr_artifacts_cleaned=notes)
    body = flat[start.end():]
    end = _END.search(body)
    if end:
        body = body[: end.start()]
    body = _ALLERGY_ADVICE.sub(" ", body)
    body, notes = clean_ocr_artifacts(body)
    if len(body) < 3:
        return None
    return IngredientSection(body, found_heading=True, ocr_artifacts_cleaned=notes)


_NET_QTY_RE = re.compile(
    r"\b(?:net\s*(?:wt\.?|weight|qty\.?|quantity|vol\.?)?[:\s]*)?(\d+(?:\.\d+)?\s*(?:kg|g|gm|mg|ml|l|oz|lb))\b",
    re.I,
)
_CONTAINS_RE = re.compile(
    r"\bcontains\s*[:\-]?\s*([^\n.;]+(?:\([^\)]*\))?)",
    re.I,
)
_MAY_CONTAIN_RE = re.compile(
    r"\b(?:may\s+contain(?:\s+traces\s+of)?|processed\s+in\s+a\s+facility\s+that\s+(?:also\s+)?(?:handles|processes)|"
    r"made\s+on\s+shared\s+equipment\s+with)\s*[:\-]?\s*([^\n.;]+)",
    re.I,
)
_MANUFACTURER_RE = re.compile(
    r"\b(?:manufactured|produced|packed|marketed|distributed)\s+by\s*[:\-]?\s*([^\n.;]{3,120})",
    re.I,
)


@dataclass(frozen=True)
class OcrObservation:
    image_id: str
    image_index: int
    raw_text: str
    confidence: float
    available: bool = True
    error: str | None = None
    brand: str = ""
    product_name: str = ""
    variant: str = ""
    net_quantity: str = ""
    ingredients_text: str = ""
    contains_text: str = ""
    may_contain_text: str = ""
    manufacturer: str = ""
    found_heading: bool = False
    cropped_or_incomplete: bool = False
    psm_used: int = 6
    panel_role: str = PanelRole.UNKNOWN_REGION.value
    ocr_artifacts_cleaned: tuple[str, ...] = ()


@dataclass(frozen=True)
class MergedOcrEvidence:
    observations: tuple[OcrObservation, ...] = ()
    ocr_available: bool = True
    combined_ingredients_text: str = ""
    contains_declarations: tuple[tuple[str, str], ...] = ()  # (image_id, text)
    may_contain_declarations: tuple[tuple[str, str], ...] = ()  # (image_id, text)
    source_image_ids: tuple[str, ...] = ()
    brands: tuple[str, ...] = ()
    product_names: tuple[str, ...] = ()
    variants: tuple[str, ...] = ()
    net_quantities: tuple[str, ...] = ()
    manufacturers: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()
    primary_index: int | None = None
    primary_confidence: float = 0.0
    found_heading: bool = False
    cropped_or_incomplete: bool = False


def extract_structured_fields(text: str, found_heading: bool = False) -> dict[str, str | bool]:
    """Extract brand/product hints, net quantity, Contains, May contain, and manufacturer."""
    raw = (text or "").strip()
    if not raw:
        return {
            "brand": "",
            "product_name": "",
            "variant": "",
            "net_quantity": "",
            "contains_text": "",
            "may_contain_text": "",
            "manufacturer": "",
            "cropped_or_incomplete": True,
        }

    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    # Heuristic: top non-ingredient lines often hold brand / product name / variant; skip noise & nutrition headers
    def _plausible_label_line(ln: str) -> bool:
        if not re.search(r"\b[a-zA-Z]{4,}\b", ln):
            return False
        compact = ln.replace(" ", "")
        if not compact:
            return False
        alnum_ratio = sum(ch.isalnum() for ch in compact) / len(compact)
        return alnum_ratio >= 0.65

    top_lines = [
        ln for ln in lines[:6]
        if not _START.search(ln)
        and not _CONTAINS_RE.search(ln)
        and not _MAY_CONTAIN_RE.search(ln)
        and not _NUTRITION_RE.search(ln)
        and not _END.search(ln)
        and _plausible_label_line(ln)
    ]
    brand = top_lines[0][:80] if len(top_lines) >= 2 else ""
    product_name = top_lines[1][:120] if len(top_lines) >= 2 else (top_lines[0][:120] if top_lines else "")
    variant = ""
    for ln in top_lines[:3]:
        m_var = re.search(r"\b(masala|classic|dark|milk|roasted|salted|unsalted|spicy|chocolate|vanilla|strawberry|mint|cheese)\b", ln, re.I)
        if m_var:
            variant = m_var.group(1).lower()
            break

    qty_m = _NET_QTY_RE.search(raw)
    net_quantity = qty_m.group(1).strip() if qty_m else ""

    contains_parts = [m.group(1).strip(" .;") for m in _CONTAINS_RE.finditer(raw) if m.group(1).strip()]
    may_contain_parts = [m.group(1).strip(" .;") for m in _MAY_CONTAIN_RE.finditer(raw) if m.group(1).strip()]
    mfr_m = _MANUFACTURER_RE.search(raw)
    manufacturer = mfr_m.group(1).strip(" .;") if mfr_m else ""

    cropped = (not found_heading) or raw.endswith((",", "-", "("))
    return {
        "brand": brand,
        "product_name": product_name,
        "variant": variant,
        "net_quantity": net_quantity,
        "contains_text": "; ".join(dict.fromkeys(contains_parts)),
        "may_contain_text": "; ".join(dict.fromkeys(may_contain_parts)),
        "manufacturer": manufacturer,
        "cropped_or_incomplete": cropped,
    }


_NUTRITION_RE = re.compile(
    r"\b(nutrition\s*(facts|information|values?)|typical\s+values|per\s+100\s*g|energy\s*[:\d]|"
    r"carbohydrates?|saturated\s+fat|total\s+fat|protein|sugars?|sodium|kcal|calories)\b",
    re.I,
)


def classify_ocr_panel(
    text: str,
    *,
    found_heading: bool,
    has_contains: bool,
    has_may_contain: bool,
) -> PanelRole:
    """Classify an OCR observation by its label panel role."""
    if found_heading:
        return PanelRole.INGREDIENTS_PANEL
    if has_contains or has_may_contain:
        return PanelRole.ALLERGEN_DECLARATION
    raw = (text or "").strip()
    if not raw:
        return PanelRole.UNKNOWN_REGION
    if len(_NUTRITION_RE.findall(raw)) >= 2:
        return PanelRole.NUTRITION_PANEL
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if lines and len(lines) <= 8:
        return PanelRole.FRONT_OF_PACK
    return PanelRole.UNKNOWN_REGION


def run_ocr_with_provenance(
    img: Image.Image,
    image_id: str = "",
    image_index: int = 0,
) -> OcrObservation:
    """Run Tesseract OCR and extract structured sections while preserving full provenance."""
    res = run_ocr(img)
    if not res.available:
        return OcrObservation(
            image_id=image_id,
            image_index=image_index,
            raw_text="",
            confidence=0.0,
            available=False,
            error="OCR engine unavailable",
            cropped_or_incomplete=True,
            panel_role=PanelRole.UNKNOWN_REGION.value,
        )
    section = extract_ingredient_section(res.text) if res.text else None
    found_heading = bool(section and section.found_heading)
    fields = extract_structured_fields(res.text, found_heading=found_heading)
    role = classify_ocr_panel(
        res.text,
        found_heading=found_heading,
        has_contains=bool(fields["contains_text"]),
        has_may_contain=bool(fields["may_contain_text"]),
    )
    # Safety policy: never treat non-ingredient panels (e.g. FRONT_OF_PACK "MILK CHOCOLATE",
    # NUTRITION_PANEL, or UNKNOWN_REGION without an Ingredients heading) as an ingredients list.
    verified_ing_text = section.ingredients_text if (section and role == PanelRole.INGREDIENTS_PANEL) else ""
    cleaned_notes = tuple(section.ocr_artifacts_cleaned) if section else ()
    discarded_unreadable = "discarded unreadable OCR fragment" in cleaned_notes
    return OcrObservation(
        image_id=image_id,
        image_index=image_index,
        raw_text=res.text,
        confidence=res.confidence,
        available=True,
        brand=str(fields["brand"]),
        product_name=str(fields["product_name"]),
        variant=str(fields["variant"]),
        net_quantity=str(fields["net_quantity"]),
        ingredients_text=verified_ing_text,
        contains_text=str(fields["contains_text"]),
        may_contain_text=str(fields["may_contain_text"]),
        manufacturer=str(fields["manufacturer"]),
        found_heading=found_heading,
        cropped_or_incomplete=bool(fields["cropped_or_incomplete"]) or discarded_unreadable,
        panel_role=role.value,
        ocr_artifacts_cleaned=cleaned_notes,
    )


def merge_ocr_observations(observations: list[OcrObservation]) -> MergedOcrEvidence:
    """Merge multi-image OCR observations without discarding provenance or separating Contains/May contain."""
    if not observations:
        return MergedOcrEvidence(observations=(), ocr_available=True)

    available = any(o.available for o in observations)
    with_ing = [o for o in observations if o.ingredients_text.strip()]
    ordered_ing = sorted(
        with_ing,
        key=lambda o: (o.found_heading, o.confidence, len(o.ingredients_text)),
        reverse=True,
    )

    seen_phrases: set[str] = set()
    seen_panels: set[str] = set()
    merged_chunks: list[str] = []
    source_ids: list[str] = []
    for obs in ordered_ing:
        norm_panel = re.sub(r"\s+", " ", obs.ingredients_text.strip().lower())
        if norm_panel in seen_panels:
            continue
        seen_panels.add(norm_panel)
        source_ids.append(obs.image_id)
        for part in re.split(r"\s*,\s*", obs.ingredients_text):
            norm = re.sub(r"\s+", " ", part.strip().lower())
            if norm and norm not in seen_phrases:
                seen_phrases.add(norm)
                merged_chunks.append(part.strip())

    seen_contains: set[str] = set()
    contains_list: list[tuple[str, str]] = []
    for o in observations:
        norm_c = re.sub(r"\s+", " ", o.contains_text.strip().lower())
        if norm_c and norm_c not in seen_contains:
            seen_contains.add(norm_c)
            contains_list.append((o.image_id, o.contains_text))
    contains_decls = tuple(contains_list)

    seen_may: set[str] = set()
    may_list: list[tuple[str, str]] = []
    for o in observations:
        norm_m = re.sub(r"\s+", " ", o.may_contain_text.strip().lower())
        if norm_m and norm_m not in seen_may:
            seen_may.add(norm_m)
            may_list.append((o.image_id, o.may_contain_text))
    may_contain_decls = tuple(may_list)

    brands = tuple(dict.fromkeys(o.brand for o in observations if o.brand.strip()))
    product_names = tuple(dict.fromkeys(o.product_name for o in observations if o.product_name.strip()))
    variants = tuple(dict.fromkeys(o.variant for o in observations if o.variant.strip()))
    net_quantities = tuple(dict.fromkeys(o.net_quantity for o in observations if o.net_quantity.strip()))
    manufacturers = tuple(dict.fromkeys(o.manufacturer for o in observations if o.manufacturer.strip()))

    conflicts: list[str] = []
    if len(variants) > 1:
        conflicts.append(f"Conflicting product variants detected across images: {', '.join(variants)}.")

    # Detect free-from claim vs ingredient/contains contradiction across images
    all_raw = " ".join(o.raw_text.lower() for o in observations)
    all_ing = (", ".join(merged_chunks) + " " + " ".join(t for _, t in contains_decls)).lower()
    free_checks = [
        ("milk", r"\b(dairy|milk|lactose)[\s\-]free\b", r"\b(milk|whey|casein|butter|cream|cheese|lactose)\b"),
        ("gluten", r"\bgluten[\s\-]free\b", r"\b(wheat|barley|rye|gluten)\b"),
        ("peanuts", r"\bpeanut[\s\-]free\b", r"\bpeanuts?\b"),
        ("tree_nuts", r"\bnut[\s\-]free\b", r"\b(almond|cashew|hazelnut|walnut|pistachio|pecan)\b"),
    ]
    for allergen, claim_re, ing_re in free_checks:
        if re.search(claim_re, all_raw) and re.search(ing_re, all_ing):
            conflicts.append(
                f"Conflicting declaration detected for {allergen.replace('_', ' ')}: package text mentions both a free-from claim and {allergen.replace('_', ' ')} ingredients."
            )

    primary = ordered_ing[0] if ordered_ing else None
    return MergedOcrEvidence(
        observations=tuple(observations),
        ocr_available=available,
        combined_ingredients_text=", ".join(merged_chunks),
        contains_declarations=contains_decls,
        may_contain_declarations=may_contain_decls,
        source_image_ids=tuple(dict.fromkeys(source_ids)),
        brands=brands,
        product_names=product_names,
        variants=variants,
        net_quantities=net_quantities,
        manufacturers=manufacturers,
        conflicts=tuple(conflicts),
        primary_index=primary.image_index if primary else None,
        primary_confidence=primary.confidence if primary else 0.0,
        found_heading=any(o.found_heading for o in ordered_ing),
        cropped_or_incomplete=all(o.cropped_or_incomplete for o in ordered_ing) if ordered_ing else True,
    )
