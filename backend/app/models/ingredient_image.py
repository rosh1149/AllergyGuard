"""IngredientImage model for cached, license-verified ingredient illustrations."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.common import TimestampMixin


class IngredientImageStatus(str, enum.Enum):
    DISCOVERED = "DISCOVERED"
    VALIDATED = "VALIDATED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    FALLBACK = "FALLBACK"


class IngredientImage(TimestampMixin, Base):
    __tablename__ = "ingredient_images"
    __table_args__ = (
        Index("ix_ingredient_images_norm_primary", "normalized_name", "is_primary"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    normalized_name: Mapped[str] = mapped_column(String(200), index=True)
    display_name: Mapped[str] = mapped_column(String(200), default="")
    concept_id: Mapped[int | None] = mapped_column(ForeignKey("ingredient_concepts.id", ondelete="SET NULL"), nullable=True, index=True)
    allergen_id: Mapped[int | None] = mapped_column(ForeignKey("allergens.id", ondelete="SET NULL"), nullable=True, index=True)

    provider: Mapped[str] = mapped_column(String(50), default="fallback")  # openverse | wikimedia | admin_upload | fallback
    source_url: Mapped[str] = mapped_column(Text, default="")
    source_page_url: Mapped[str] = mapped_column(Text, default="")
    image_title: Mapped[str] = mapped_column(String(300), default="")
    creator: Mapped[str] = mapped_column(String(200), default="")
    license_name: Mapped[str] = mapped_column(String(100), default="")
    license_url: Mapped[str] = mapped_column(Text, default="")
    license_version: Mapped[str] = mapped_column(String(40), default="")
    attribution: Mapped[str] = mapped_column(Text, default="")

    storage_path: Mapped[str] = mapped_column(String(300), default="")
    mime_type: Mapped[str] = mapped_column(String(80), default="")
    width: Mapped[int] = mapped_column(Integer, default=0)
    height: Mapped[int] = mapped_column(Integer, default=0)
    image_type: Mapped[str] = mapped_column(String(40), default="fallback_sticker")  # illustration | photo | fallback_sticker
    fallback_category: Mapped[str] = mapped_column(String(50), default="custom")

    relevance_score: Mapped[float] = mapped_column(Float, default=0.0)
    verification_status: Mapped[str] = mapped_column(
        String(30), default=IngredientImageStatus.FALLBACK.value, index=True
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True)
    is_fallback: Mapped[bool] = mapped_column(Boolean, default=False)
    error_message: Mapped[str] = mapped_column(Text, default="")
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
