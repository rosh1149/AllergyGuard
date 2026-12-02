"""Centralized Google Gemini Developer API (free-tier) service.

Safety invariants:
- Server-side API key only; never exposed to the frontend.
- Never overrides deterministic allergen outcomes, SOURCE_POLICY, or confidence.
- Every structured response is validated with Pydantic before returning.
- Returns None on missing key, disabled flag, rate limit, timeout, or invalid JSON,
  allowing every caller to fall back cleanly to deterministic behaviour.
"""

from __future__ import annotations

import logging
import re
import threading
import time
from collections import deque
from typing import TypeVar

from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.packaged.images import to_jpeg_bytes

log = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

_SAFETY_FORBIDDEN = re.compile(
    r"\b(is|are|it's|looks|seems|should be|perfectly|completely|totally)\s+(safe|fine|ok|okay)\b"
    r"|\bsafe\s+(to|for)\s+(eat|consume|you)\b|\ballergen[\s-]free\b|\bno\s+risk\b|(?<!not a )(?<!no )\bguarantee",
    re.I,
)


# ---------- Structured Output Schemas ----------


class OcrCorrectionSuggestion(BaseModel):
    original_fragment: str
    suggested_text: str
    reason: str
    is_compound: bool = False


class OcrInterpretation(BaseModel):
    suggested_statement: str = ""
    suggestions: list[OcrCorrectionSuggestion] = Field(default_factory=list)
    compound_groups: list[str] = Field(default_factory=list)
    unverified_note: str = "AI suggestions are unverified and must be confirmed against the physical label."


class StaffQuestionsOut(BaseModel):
    questions: list[str] = Field(default_factory=list)


class RecipeAssistItem(BaseModel):
    original: str
    standardized_name: str
    candidate_allergens: list[str] = Field(default_factory=list)
    is_compound: bool = False
    note: str = ""


class RecipeDraftAssist(BaseModel):
    items: list[RecipeAssistItem] = Field(default_factory=list)
    compound_groups: list[str] = Field(default_factory=list)
    notes: str = "Suggestions only. Review and confirm every ingredient before saving."


class ProductGuessOut(BaseModel):
    is_packaged_food: bool = False
    brand: str = ""
    product_name: str = ""
    variant: str = ""
    size: str = ""
    barcode_digits: str = ""
    confidence: float = 0.0


class DishGuessOut(BaseModel):
    is_food: bool = False
    dish_description: str = ""
    menu_choice: str = ""
    confidence: float = 0.0


class PublicRecipeSourceOut(BaseModel):
    title: str
    url: str


class PublicRecipeOut(BaseModel):
    dish: str = ""
    ingredients: list[str] = Field(default_factory=list)
    sources: list[PublicRecipeSourceOut] = Field(default_factory=list)


class GeminiService:
    """Centralized, rate-limited Gemini Developer API client."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._timestamps: deque[float] = deque()

    def is_available(self) -> bool:
        s = get_settings()
        return bool(s.gemini_enabled and s.gemini_api_key.strip())

    def model_name(self) -> str:
        return get_settings().gemini_model or "gemini-2.5-flash"

    def _allow_request(self) -> bool:
        limit = max(1, get_settings().gemini_rate_limit_per_minute)
        now = time.monotonic()
        with self._lock:
            while self._timestamps and now - self._timestamps[0] > 60.0:
                self._timestamps.popleft()
            if len(self._timestamps) >= limit:
                return False
            self._timestamps.append(now)
            return True

    def _client(self):
        if not self.is_available():
            return None
        try:
            from google import genai
        except ImportError:
            log.warning("google-genai package is not installed; falling back to deterministic mode.")
            return None
        s = get_settings()
        return genai.Client(api_key=s.gemini_api_key.strip())

    def _generate_text(
        self,
        *,
        system_instruction: str,
        contents: list | str,
        timeout: float | None = None,
        use_search: bool = False,
    ) -> tuple[str | None, list[tuple[str, str]]]:
        client = self._client()
        if client is None or not self._allow_request():
            return None, []
        from google.genai import types

        s = get_settings()
        t_out = timeout or s.gemini_timeout_seconds
        tools = [types.Tool(google_search=types.GoogleSearch())] if use_search else None
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.2,
            max_output_tokens=1500,
            http_options=types.HttpOptions(timeout=int(t_out * 1000)),
            tools=tools,
        )
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=self.model_name(),
                    contents=contents,
                    config=config,
                )
                text = (resp.text or "").strip()
                urls: list[tuple[str, str]] = []
                if use_search and getattr(resp, "candidates", None):
                    meta = getattr(resp.candidates[0], "grounding_metadata", None)
                    for ch in getattr(meta, "grounding_chunks", None) or []:
                        web = getattr(ch, "web", None)
                        if web and getattr(web, "uri", None):
                            urls.append((getattr(web, "title", "") or web.uri, web.uri))
                return text or None, urls
            except Exception as exc:
                msg = str(exc).lower()
                if "429" in msg or "quota" in msg or "resource_exhausted" in msg:
                    log.warning("Gemini rate limit/quota hit; falling back immediately.")
                    return None, []
                log.warning("Gemini call failed (attempt %d): %s", attempt + 1, type(exc).__name__)
                if attempt == 0:
                    time.sleep(0.3)
        return None, []

    def _generate_structured(
        self,
        *,
        system_instruction: str,
        contents: list | str,
        schema: type[T],
        timeout: float | None = None,
    ) -> T | None:
        client = self._client()
        if client is None or not self._allow_request():
            return None
        from google.genai import types

        s = get_settings()
        t_out = timeout or s.gemini_timeout_seconds
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.1,
            max_output_tokens=1500,
            response_mime_type="application/json",
            response_schema=schema,
            http_options=types.HttpOptions(timeout=int(t_out * 1000)),
        )
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=self.model_name(),
                    contents=contents,
                    config=config,
                )
                raw = (resp.text or "").strip()
                if not raw:
                    return None
                return schema.model_validate_json(raw)
            except Exception as exc:
                msg = str(exc).lower()
                if "429" in msg or "quota" in msg or "resource_exhausted" in msg:
                    log.warning("Gemini rate limit/quota hit; falling back immediately.")
                    return None
                log.warning("Gemini structured call failed (attempt %d): %s", attempt + 1, type(exc).__name__)
                if attempt == 0:
                    time.sleep(0.3)
        return None

    # ---------- 7 Domain Methods ----------

    def generate_explanation(self, payload_json: str, system_prompt: str) -> str | None:
        limit = get_settings().gemini_max_input_chars
        text, _ = self._generate_text(
            system_instruction=system_prompt,
            contents=payload_json[:limit],
        )
        return text

    def interpret_ocr_ingredients(self, ocr_text: str) -> OcrInterpretation | None:
        clean_in = (ocr_text or "").strip()[: get_settings().gemini_max_input_chars]
        if len(clean_in) < 3:
            return None
        sys_prompt = (
            "You help clean noisy OCR text from packaged food ingredient labels. "
            "Never delete ingredients, never invent ingredients, and never claim food is safe. "
            "Suggest possible OCR typo fixes and compound ingredient groupings as unverified suggestions only."
        )
        return self._generate_structured(
            system_instruction=sys_prompt,
            contents=f"OCR text:\n{clean_in}",
            schema=OcrInterpretation,
        )

    def generate_staff_questions(self, context_json: str, dish: str) -> list[str] | None:
        sys_prompt = (
            "Write 3 to 5 short, polite, practical questions a customer with food allergies should ask "
            "restaurant staff about this dish. Use ONLY facts in the JSON context. Never invent ingredients, "
            "never answer on behalf of the restaurant, and never claim the dish is safe."
        )
        out = self._generate_structured(
            system_instruction=sys_prompt,
            contents=f"Dish: {dish}\nContext:\n{context_json[:get_settings().gemini_max_input_chars]}",
            schema=StaffQuestionsOut,
        )
        if not out or not out.questions:
            return None
        safe_qs = [q.strip() for q in out.questions if q.strip() and not _SAFETY_FORBIDDEN.search(q)]
        return safe_qs[:6] or None

    def assist_recipe_draft(self, raw_text: str, kb_terms: list[str]) -> RecipeDraftAssist | None:
        clean_in = (raw_text or "").strip()[: get_settings().gemini_max_input_chars]
        if len(clean_in) < 2:
            return None
        vocab = ", ".join(kb_terms[:120])
        sys_prompt = (
            "You assist restaurant staff by splitting pasted recipe ingredient text into standardized "
            "ingredient names, noting possible compound groups and potential regulated allergens to check. "
            "Suggestions only — never claim a dish is allergen-free."
        )
        return self._generate_structured(
            system_instruction=sys_prompt,
            contents=f"Recipe text:\n{clean_in}\n\nKnown terms reference:\n{vocab}",
            schema=RecipeDraftAssist,
        )

    def identify_product(self, images) -> ProductGuessOut | None:
        if not images or not self.is_available():
            return None
        from google.genai import types

        parts = [
            types.Part.from_bytes(data=to_jpeg_bytes(img), mime_type="image/jpeg")
            for img in images[:3]
        ]
        parts.append(
            "Identify the packaged food product in these photos for a database lookup. "
            "Report only printed brand, product_name, variant, size, and barcode_digits if clearly visible. "
            "Do not list ingredients or allergens."
        )
        out = self._generate_structured(
            system_instruction="Extract visible packaged product identity only.",
            contents=parts,
            schema=ProductGuessOut,
            timeout=30.0,
        )
        if out:
            out.confidence = min(max(out.confidence, 0.0), 1.0)
        return out

    def identify_restaurant_dish(self, images, menu_names: list[str]) -> DishGuessOut | None:
        if not images or not self.is_available():
            return None
        from google.genai import types

        menu = "\n".join(f"- {n}" for n in menu_names[:60]) if menu_names else "(no menu available)"
        parts = [
            types.Part.from_bytes(data=to_jpeg_bytes(img), mime_type="image/jpeg")
            for img in images[:3]
        ]
        parts.append(
            f"Identify the prepared dish in the photo.\nRestaurant menu:\n{menu}\n"
            "If one menu item clearly matches, copy its exact name into menu_choice; otherwise leave menu_choice empty. "
            "Do not list ingredients."
        )
        out = self._generate_structured(
            system_instruction="Identify dish appearance against menu only.",
            contents=parts,
            schema=DishGuessOut,
            timeout=30.0,
        )
        if out:
            out.confidence = min(max(out.confidence, 0.0), 1.0)
        return out

    def discover_public_recipe(self, dish: str, context: str) -> PublicRecipeOut | None:
        clean_dish = (dish or "").strip()
        if not clean_dish or not self.is_available():
            return None
        prompt = (
            f"Find 2-3 typical public recipes for '{clean_dish}'"
            + (f" ({context})" if context else "")
            + ". List common ingredients (including sauces, cooking fats, stocks, garnishes) as a plain comma-separated list. "
            "These are general public examples only, never a restaurant's own recipe."
        )
        text, urls = self._generate_text(
            system_instruction="Return common recipe ingredients factually from search results.",
            contents=prompt,
            use_search=True,
            timeout=25.0,
        )
        if not text:
            return None
        # Parse comma/newline-separated ingredient candidates safely
        raw_items = [x.strip(" -•*\t.") for x in re.split(r"[,;\n]+", text) if x.strip()]
        sources = [PublicRecipeSourceOut(title=t[:120], url=u) for t, u in urls if u.startswith(("http://", "https://"))][:5]
        return PublicRecipeOut(dish=clean_dish, ingredients=raw_items[:60], sources=sources)


llm_service = GeminiService()
