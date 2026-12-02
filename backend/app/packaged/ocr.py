"""OCR of ingredient labels (Tesseract) and extraction of the ingredient statement."""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass

from PIL import Image

from app.core.config import get_settings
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
# Things that follow the ingredient statement on a label.
_END = re.compile(
    r"\b(nutrition(al)?\s+(information|facts|values?)|typical\s+values|per\s+100\s*g|energy\s*[:\d]|"
    r"storage|store\s+in|keep\s+(refrigerated|in\s+a)|best\s+before|use\s+by|net\s+(wt|weight)|"
    r"manufactured\s+by|distributed\s+by|produced\s+by|packed\s+by|serving\s+suggestion|"
    r"directions|preparation|cooking\s+instructions)\b",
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


def clean_ocr_artifacts(text: str) -> tuple[str, list[str]]:
    """Clean common label OCR layout/symbol artifacts while keeping original words traceable."""
    notes: list[str] = []
    cleaned = text
    # Bullet/pipe separators frequently misread from packaging bullets
    if re.search(r"[•·▪▫►◆■|]", cleaned):
        cleaned = re.sub(r"\s*[•·▪▫►◆■]+\s*", ", ", cleaned)
        cleaned = re.sub(r"\s*\|\s*", " ", cleaned)
        notes.append("replaced OCR bullet/pipe separators")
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
