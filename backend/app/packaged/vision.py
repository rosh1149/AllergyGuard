"""Product identification from photos using a replaceable VisionProvider strategy.

Safety invariants:
- Vision is supporting identity evidence only; never authoritative product truth.
- Vision never establishes ingredient truth or produces a trusted physical barcode.
- Local vision models (SmolVLM2-2.2B-Instruct / Qwen2.5-VL-3B-Instruct) are accessed via an
  optional external HTTP inference service so FastAPI workers remain lightweight and CPU-safe.
"""

from __future__ import annotations

import base64
import json
import logging
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.llm import ProductGuessOut, _extract_json_block, _extract_message_text, llm_service
from app.packaged.images import to_jpeg_bytes

log = logging.getLogger(__name__)


class ProductGuess(BaseModel):
    is_packaged_food: bool = Field(description="True if the photos show a packaged food or drink product.")
    brand: str = Field(description="Brand exactly as printed, or empty if not visible.")
    product_name: str = Field(description="Product name as printed, or empty if not visible.")
    variant: str = Field(description="Flavour/variant as printed, or empty.")
    size: str = Field(description="Net quantity as printed, e.g. '200 g', or empty.")
    barcode_digits: str = Field(description="Barcode digits if clearly legible, else empty.")
    confidence: float = Field(description="0 to 1: how sure you are the brand and product name are right.")
    packaging_type: str = Field(default="", description="Optional packaging type (pouch, bottle, box, tin, jar).")
    uncertainty: str = Field(default="", description="Any ambiguity or occluded text observed.")
    image_refs: list[int] = Field(default_factory=list, description="1-based photo indices inspected.")
    provider: str = Field(default="", description="Vision provider identifier.")


class VisionProvider(Protocol):
    name: str

    def is_available(self) -> bool: ...

    def identify_packaged(self, images: list[Any]) -> ProductGuess | None: ...


class OpenRouterVisionProvider:
    name = "openrouter"

    def is_available(self) -> bool:
        return llm_service.is_available()

    def identify_packaged(self, images: list[Any]) -> ProductGuess | None:
        out = llm_service.identify_product(images)
        if out is None:
            return None
        return ProductGuess(
            **out.model_dump(),
            image_refs=list(range(1, min(len(images), 3) + 1)),
            provider=self.name,
        )


class LocalHttpVisionProvider:
    """Client for an external local VLM inference service (OpenAI-compatible /v1/chat/completions)."""

    def __init__(self, base_url: str, model: str, timeout: float = 25.0) -> None:
        self.base_url = base_url.strip().rstrip("/")
        self.model = model.strip() or "HuggingFaceTB/SmolVLM2-2.2B-Instruct"
        self.timeout = timeout
        self.name = f"local_http:{self.model}"

    def is_available(self) -> bool:
        return bool(self.base_url)

    def health_check(self) -> bool:
        if not self.is_available():
            return False
        base = self.base_url.removesuffix("/v1/chat/completions").removesuffix("/chat/completions")
        try:
            with httpx.Client(timeout=3.0) as client:
                r = client.get(f"{base}/health")
                if r.status_code < 400:
                    return True
                r2 = client.get(f"{base}/v1/models")
                return r2.status_code < 400
        except httpx.HTTPError:
            return False

    def identify_packaged(self, images: list[Any]) -> ProductGuess | None:
        if not images or not self.is_available():
            return None
        content: list[dict[str, Any]] = [
            {
                "type": "text",
                "text": (
                    "Identify the packaged food product in these photos. "
                    "Return JSON matching ProductGuessOut (is_packaged_food, brand, product_name, "
                    "variant, size, barcode_digits, confidence). Do not list ingredients or allergens."
                ),
            }
        ]
        for img in images[:3]:
            b64 = base64.b64encode(to_jpeg_bytes(img)).decode("ascii")
            content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})

        endpoint = (
            self.base_url
            if self.base_url.endswith("/chat/completions")
            else f"{self.base_url}/v1/chat/completions"
        )
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "Extract visible packaged product identity only as JSON."},
                {"role": "user", "content": content},
            ],
            "temperature": 0.1,
            "max_tokens": 500,
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(endpoint, json=payload)
            if resp.status_code >= 400:
                log.warning("Local vision service returned HTTP %d", resp.status_code)
                return None
            raw = _extract_message_text(resp.json())
            if not raw:
                return None
            try:
                parsed = ProductGuessOut.model_validate_json(raw)
            except Exception:
                parsed = ProductGuessOut.model_validate_json(_extract_json_block(raw))
        except Exception as exc:
            log.warning("Local vision service unavailable: %s", type(exc).__name__)
            return None

        parsed.confidence = min(max(parsed.confidence, 0.0), 1.0)
        return ProductGuess(
            **parsed.model_dump(),
            image_refs=list(range(1, min(len(images), 3) + 1)),
            provider=self.name,
        )


class DisabledVisionProvider:
    name = "disabled"

    def is_available(self) -> bool:
        return False

    def identify_packaged(self, images: list[Any]) -> ProductGuess | None:
        return None


def get_vision_provider() -> VisionProvider:
    s = get_settings()
    mode = (s.vision_provider or "openrouter").strip().lower()
    if mode == "disabled":
        return DisabledVisionProvider()
    if mode == "local_http":
        return LocalHttpVisionProvider(
            base_url=s.local_vision_service_url,
            model=s.local_vision_model,
            timeout=s.vision_timeout_seconds,
        )
    return OpenRouterVisionProvider()


@dataclass(frozen=True)
class VisionEscalationDecision:
    should_run: bool
    reason: str


def should_escalate_to_vision(
    *,
    has_images: bool,
    use_vision: bool,
    physical_barcodes: list[str],
    barcode_lookup_failed: bool,
    barcode_product_found: bool,
    barcode_product_complete: bool,
    ocr_brand: str = "",
    ocr_product_name: str = "",
    ocr_variant: str = "",
    product_brand: str = "",
    product_name: str = "",
    product_variant: str = "",
    user_product_name: str = "",
    poor_image_quality: bool = False,
) -> VisionEscalationDecision:
    """Decide whether conditional vision escalation is needed based on progressive evidence."""
    if not has_images or not use_vision:
        return VisionEscalationDecision(False, "disabled_or_no_images")
    if not physical_barcodes:
        return VisionEscalationDecision(True, "no_physical_barcode")
    if barcode_lookup_failed:
        return VisionEscalationDecision(True, "barcode_lookup_failed")
    if not barcode_product_found:
        return VisionEscalationDecision(True, "barcode_product_not_found")
    if not barcode_product_complete:
        return VisionEscalationDecision(True, "barcode_record_incomplete")

    from app.core.similarity import name_similarity

    # Check if OCR brand/product or user-entered product conflicts with barcode-linked record
    rec_label = " ".join(p for p in (product_brand, product_name) if p).strip()
    if rec_label and user_product_name.strip():
        if name_similarity(user_product_name.strip(), rec_label) < 0.45:
            return VisionEscalationDecision(True, "user_input_conflicts_with_barcode_record")
    if rec_label and (ocr_brand or ocr_product_name):
        ocr_label = " ".join(p for p in (ocr_brand, ocr_product_name) if p).strip()
        if ocr_label and name_similarity(ocr_label, rec_label) < 0.50:
            return VisionEscalationDecision(True, "ocr_conflicts_with_barcode_record")
    if ocr_variant and product_variant and ocr_variant.lower() not in product_variant.lower():
        return VisionEscalationDecision(True, "product_variant_ambiguous_or_conflicting")
    if poor_image_quality and not (ocr_brand or ocr_product_name):
        return VisionEscalationDecision(True, "poor_image_quality_insufficient_identity")

    return VisionEscalationDecision(False, "corroborated_by_barcode_and_record")


def identify_product(images) -> ProductGuess | None:
    provider = get_vision_provider()
    return provider.identify_packaged(list(images))
