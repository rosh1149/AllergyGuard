"""Centralized OpenRouter API (OpenAI-compatible Chat Completions) service.

Safety invariants:
- Server-side API key only; never exposed to the frontend or logged.
- Never overrides deterministic allergen outcomes, SOURCE_POLICY, or confidence.
- Every structured response is validated with Pydantic before returning.
- Returns None on missing key, disabled flag, rate limit, timeout, HTTP error, or invalid JSON,
  allowing every caller to fall back cleanly to deterministic behaviour.
"""

from __future__ import annotations

import base64
import json
import logging
import re
import threading
import time
from collections import deque
from typing import Any, TypeVar

import httpx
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

_NON_RETRYABLE_STATUSES = {401, 403, 404, 408, 413, 429}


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


def _extract_json_block(raw: str) -> str:
    """Extract a JSON object from markdown code fences or surrounding prose."""
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S | re.I)
    if fence:
        return fence.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        return text[start : end + 1]
    return text


def _extract_message_text(data: dict[str, Any]) -> str:
    """Safely extract text content from an OpenAI-compatible chat completion response."""
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices:
        return ""
    msg = choices[0].get("message") if isinstance(choices[0], dict) else None
    if not isinstance(msg, dict):
        return ""
    content = msg.get("content")
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = [
            item.get("text", "")
            for item in content
            if isinstance(item, dict) and item.get("type") == "text"
        ]
        return "\n".join(p for p in parts if p).strip()
    return ""


class OpenRouterService:
    """Centralized, rate-limited OpenRouter Chat Completions client."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._timestamps: deque[float] = deque()

    def is_available(self) -> bool:
        s = get_settings()
        return bool(
            s.llm_provider.strip().lower() == "openrouter"
            and s.openrouter_enabled
            and s.openrouter_api_key.strip()
        )

    def model_name(self) -> str:
        return get_settings().openrouter_model.strip() or "openrouter/free"

    def vision_model_name(self) -> str:
        s = get_settings()
        return s.openrouter_vision_model.strip() or self.model_name()

    def _allow_request(self) -> bool:
        limit = max(1, get_settings().openrouter_rate_limit_per_minute)
        now = time.monotonic()
        with self._lock:
            while self._timestamps and now - self._timestamps[0] > 60.0:
                self._timestamps.popleft()
            if len(self._timestamps) >= limit:
                return False
            self._timestamps.append(now)
            return True

    def _headers(self) -> dict[str, str]:
        s = get_settings()
        headers = {
            "Authorization": f"Bearer {s.openrouter_api_key.strip()}",
            "Content-Type": "application/json",
            "X-Title": s.openrouter_app_name.strip() or "AllergyGuard",
        }
        if s.openrouter_site_url.strip():
            headers["HTTP-Referer"] = s.openrouter_site_url.strip()
        return headers

    def _endpoint(self) -> str:
        base = get_settings().openrouter_base_url.strip().rstrip("/") or "https://openrouter.ai/api/v1"
        return f"{base}/chat/completions"

    def _http_client(self, timeout: float) -> httpx.Client:
        return httpx.Client(timeout=timeout)

    def _post_chat_completions(
        self,
        *,
        messages: list[dict[str, Any]],
        model: str,
        temperature: float,
        timeout: float | None = None,
        json_mode: bool = False,
    ) -> str | None:
        if not self.is_available() or not self._allow_request():
            return None

        s = get_settings()
        t_out = timeout or s.openrouter_timeout_seconds
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 1500,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        for attempt in range(2):
            try:
                with self._http_client(t_out) as client:
                    resp = client.post(
                        self._endpoint(),
                        headers=self._headers(),
                        json=payload,
                    )
            except httpx.TimeoutException:
                log.warning("OpenRouter request timed out (attempt %d).", attempt + 1)
                return None
            except httpx.HTTPError as exc:
                log.warning("OpenRouter network error (attempt %d): %s", attempt + 1, type(exc).__name__)
                if attempt == 0:
                    time.sleep(0.3)
                    continue
                return None

            status = resp.status_code
            if status in _NON_RETRYABLE_STATUSES:
                log.warning("OpenRouter returned HTTP %d; falling back immediately.", status)
                return None

            # Some free or open-weight models reject response_format={"type": "json_object"} with 400/422
            if status in (400, 422) and "response_format" in payload and attempt == 0:
                payload.pop("response_format", None)
                continue

            if status >= 500:
                log.warning("OpenRouter server error HTTP %d (attempt %d).", status, attempt + 1)
                if attempt == 0:
                    time.sleep(0.3)
                    continue
                return None

            if status >= 400:
                log.warning("OpenRouter client error HTTP %d.", status)
                return None

            try:
                data = resp.json()
            except ValueError:
                log.warning("OpenRouter returned invalid JSON payload.")
                return None

            text = _extract_message_text(data)
            return text or None

        return None

    def _generate_text(
        self,
        *,
        system_instruction: str,
        user_content: str | list[dict[str, Any]],
        model: str | None = None,
        timeout: float | None = None,
    ) -> str | None:
        return self._post_chat_completions(
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": user_content},
            ],
            model=model or self.model_name(),
            temperature=0.2,
            timeout=timeout,
            json_mode=False,
        )

    def _generate_structured(
        self,
        *,
        system_instruction: str,
        user_content: str | list[dict[str, Any]],
        schema: type[T],
        model: str | None = None,
        timeout: float | None = None,
    ) -> T | None:
        schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=True)
        full_system = (
            f"{system_instruction}\n\n"
            f"Respond with ONLY valid JSON matching this JSON schema (no markdown or extra prose):\n{schema_json}"
        )
        raw = self._post_chat_completions(
            messages=[
                {"role": "system", "content": full_system},
                {"role": "user", "content": user_content},
            ],
            model=model or self.model_name(),
            temperature=0.1,
            timeout=timeout,
            json_mode=True,
        )
        if not raw:
            return None
        try:
            return schema.model_validate_json(raw)
        except Exception:
            extracted = _extract_json_block(raw)
            try:
                return schema.model_validate_json(extracted)
            except Exception as exc:
                log.warning("OpenRouter structured output validation failed: %s", type(exc).__name__)
                return None

    # ---------- 7 Domain Methods ----------

    def generate_explanation(self, payload_json: str, system_prompt: str) -> str | None:
        limit = get_settings().openrouter_max_input_chars
        return self._generate_text(
            system_instruction=system_prompt,
            user_content=payload_json[:limit],
        )

    def interpret_ocr_ingredients(self, ocr_text: str) -> OcrInterpretation | None:
        clean_in = (ocr_text or "").strip()[: get_settings().openrouter_max_input_chars]
        if len(clean_in) < 3:
            return None
        sys_prompt = (
            "You help clean noisy OCR text from packaged food ingredient labels. "
            "Never delete ingredients, never invent ingredients, and never claim food is safe. "
            "Suggest possible OCR typo fixes and compound ingredient groupings as unverified suggestions only."
        )
        return self._generate_structured(
            system_instruction=sys_prompt,
            user_content=f"OCR text:\n{clean_in}",
            schema=OcrInterpretation,
        )

    def generate_staff_questions(self, context_json: str, dish: str) -> list[str] | None:
        sys_prompt = (
            "Write 3 to 5 short, polite, practical questions a customer with food allergies should ask "
            "restaurant staff about this dish. Use ONLY facts in the JSON context. Never invent ingredients, "
            "never answer on behalf of the restaurant, and never claim the dish is safe."
        )
        limit = get_settings().openrouter_max_input_chars
        out = self._generate_structured(
            system_instruction=sys_prompt,
            user_content=f"Dish: {dish}\nContext:\n{context_json[:limit]}",
            schema=StaffQuestionsOut,
        )
        if not out or not out.questions:
            return None
        safe_qs = [q.strip() for q in out.questions if q.strip() and not _SAFETY_FORBIDDEN.search(q)]
        return safe_qs[:6] or None

    def assist_recipe_draft(self, raw_text: str, kb_terms: list[str]) -> RecipeDraftAssist | None:
        clean_in = (raw_text or "").strip()[: get_settings().openrouter_max_input_chars]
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
            user_content=f"Recipe text:\n{clean_in}\n\nKnown terms reference:\n{vocab}",
            schema=RecipeDraftAssist,
        )

    def _vision_content(self, prompt: str, images: list[Any]) -> list[dict[str, Any]]:
        content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        for img in images[:3]:
            b64 = base64.b64encode(to_jpeg_bytes(img)).decode("ascii")
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
                }
            )
        return content

    def identify_product(self, images) -> ProductGuessOut | None:
        if not images or not self.is_available():
            return None
        prompt = (
            "Identify the packaged food product in these photos for a database lookup. "
            "Report only printed brand, product_name, variant, size, and barcode_digits if clearly visible. "
            "Do not list ingredients or allergens."
        )
        out = self._generate_structured(
            system_instruction="Extract visible packaged product identity only.",
            user_content=self._vision_content(prompt, images),
            schema=ProductGuessOut,
            model=self.vision_model_name(),
            timeout=30.0,
        )
        if out:
            out.confidence = min(max(out.confidence, 0.0), 1.0)
        return out

    def identify_restaurant_dish(self, images, menu_names: list[str]) -> DishGuessOut | None:
        if not images or not self.is_available():
            return None
        menu = "\n".join(f"- {n}" for n in menu_names[:60]) if menu_names else "(no menu available)"
        prompt = (
            f"Identify the prepared dish in the photo.\nRestaurant menu:\n{menu}\n"
            "If one menu item clearly matches, copy its exact name into menu_choice; otherwise leave menu_choice empty. "
            "Do not list ingredients."
        )
        out = self._generate_structured(
            system_instruction="Identify dish appearance against menu only.",
            user_content=self._vision_content(prompt, images),
            schema=DishGuessOut,
            model=self.vision_model_name(),
            timeout=30.0,
        )
        if out:
            out.confidence = min(max(out.confidence, 0.0), 1.0)
        return out

    def discover_public_recipe(self, dish: str, context: str) -> PublicRecipeOut | None:
        clean_dish = (dish or "").strip()
        if not clean_dish or not self.is_available():
            return None

        urls: list[tuple[str, str]] = []
        try:
            from app.sources.web import search_provider

            provider = search_provider()
            if provider is not None:
                query = f"{clean_dish} {context} recipe ingredients".strip()
                with self._http_client(get_settings().web_timeout_seconds) as client:
                    urls = provider.search(client, query)[:5]
        except Exception as exc:
            log.warning("Optional web search for public recipe failed: %s", type(exc).__name__)
            urls = []

        search_summary = ""
        if urls:
            search_summary = "\nSearch results:\n" + "\n".join(f"- {title}: {url}" for url, title in urls)

        prompt = (
            f"Find 2-3 typical public recipes for '{clean_dish}'"
            + (f" ({context})" if context else "")
            + ". List common ingredients (including sauces, cooking fats, stocks, garnishes) as a plain comma-separated list. "
            "These are general public examples only, never a restaurant's own recipe."
            + search_summary
        )
        text = self._generate_text(
            system_instruction="Return common recipe ingredients as a concise comma-separated list.",
            user_content=prompt,
            timeout=25.0,
        )
        if not text:
            return None
        raw_items = [x.strip(" -•*\t.") for x in re.split(r"[,;\n]+", text) if x.strip()]
        sources = [
            PublicRecipeSourceOut(title=title[:120], url=url)
            for url, title in urls
            if url.startswith(("http://", "https://"))
        ][:5]
        return PublicRecipeOut(dish=clean_dish, ingredients=raw_items[:60], sources=sources)


llm_service = OpenRouterService()
