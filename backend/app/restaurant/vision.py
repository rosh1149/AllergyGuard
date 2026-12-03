"""Dish recognition from a photo with OpenRouter Vision (optional; needs OPENROUTER_API_KEY)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.llm import llm_service


class DishGuess(BaseModel):
    is_food: bool = Field(description="True if the photo shows a prepared dish or meal.")
    dish_description: str = Field(description="Short name of the dish as commonly known, e.g. 'butter chicken'.")
    menu_choice: str = Field(description="The menu item name, copied exactly, that best matches the photo, or empty if none match.")
    confidence: float = Field(description="0 to 1: how sure you are about menu_choice (or the dish name if no menu).")


def identify_dish(images, menu_names: list[str]) -> DishGuess | None:
    out = llm_service.identify_restaurant_dish(images, menu_names)
    if out is None:
        return None
    return DishGuess(**out.model_dump())
