"""Product identification from photos with Gemini Vision (optional; needs GEMINI_API_KEY)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.llm import llm_service


class ProductGuess(BaseModel):
    is_packaged_food: bool = Field(description="True if the photos show a packaged food or drink product.")
    brand: str = Field(description="Brand exactly as printed, or empty if not visible.")
    product_name: str = Field(description="Product name as printed, or empty if not visible.")
    variant: str = Field(description="Flavour/variant as printed, or empty.")
    size: str = Field(description="Net quantity as printed, e.g. '200 g', or empty.")
    barcode_digits: str = Field(description="Barcode digits if clearly legible, else empty.")
    confidence: float = Field(description="0 to 1: how sure you are the brand and product name are right.")


def identify_product(images) -> ProductGuess | None:
    out = llm_service.identify_product(images)
    if out is None:
        return None
    return ProductGuess(**out.model_dump())
