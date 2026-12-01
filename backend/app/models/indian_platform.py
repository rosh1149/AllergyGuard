"""AllergyGuard 3.0 models: Indian ingredient dictionary, regional dishes, product comparisons,
label learning progress, personal allergy passport + revocable share tokens, community corrections,
and allergen awareness cards."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.common import TimestampMixin, utcnow


class IndianIngredient(TimestampMixin, Base):
    __tablename__ = "indian_ingredients"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    name_en: Mapped[str] = mapped_column(String(200), index=True)
    name_mr: Mapped[str] = mapped_column(String(200), default="")
    name_hi: Mapped[str] = mapped_column(String(200), default="")
    alternate_names: Mapped[list] = mapped_column(JSON, default=list)
    scientific_name: Mapped[str] = mapped_column(String(200), default="")
    category: Mapped[str] = mapped_column(String(80), index=True)
    description_en: Mapped[str] = mapped_column(Text, default="")
    description_mr: Mapped[str] = mapped_column(Text, default="")
    description_hi: Mapped[str] = mapped_column(Text, default="")
    culinary_uses: Mapped[list] = mapped_column(JSON, default=list)
    regional_usage: Mapped[list] = mapped_column(JSON, default=list)
    typical_composition: Mapped[list] = mapped_column(JSON, default=list)
    # [{allergen_code, certainty: "confirmed"|"possible"|"unknown", note}]
    allergen_links: Mapped[list] = mapped_column(JSON, default=list)
    hidden_label_names: Mapped[list] = mapped_column(JSON, default=list)
    cross_contact_notes: Mapped[str] = mapped_column(Text, default="")
    sources: Mapped[list] = mapped_column(JSON, default=list)
    verification_status: Mapped[str] = mapped_column(String(30), default="unverified", index=True)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    concept_slug: Mapped[str | None] = mapped_column(String(80))
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)


class IndianDish(TimestampMixin, Base):
    __tablename__ = "indian_dishes"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    name_en: Mapped[str] = mapped_column(String(200), index=True)
    name_mr: Mapped[str] = mapped_column(String(200), default="")
    name_hi: Mapped[str] = mapped_column(String(200), default="")
    region: Mapped[str] = mapped_column(String(80), index=True)
    cuisine: Mapped[str] = mapped_column(String(80), index=True)
    description_en: Mapped[str] = mapped_column(Text, default="")
    description_mr: Mapped[str] = mapped_column(Text, default="")
    description_hi: Mapped[str] = mapped_column(Text, default="")
    # {base: [], gravy: [], spices: [], garnish: [], oils: [], optional: []}
    ingredients_breakdown: Mapped[dict] = mapped_column(JSON, default=dict)
    variations: Mapped[list] = mapped_column(JSON, default=list)
    # [{allergen_code, certainty, source_part, note}]
    potential_allergens: Mapped[list] = mapped_column(JSON, default=list)
    hidden_allergen_notes: Mapped[list] = mapped_column(JSON, default=list)
    preparation_questions: Mapped[list] = mapped_column(JSON, default=list)
    sources: Mapped[list] = mapped_column(JSON, default=list)
    verification_status: Mapped[str] = mapped_column(String(30), default="unverified", index=True)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)


class ProductComparison(Base):
    __tablename__ = "product_comparisons"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200), default="")
    items: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class LearningProgress(Base):
    __tablename__ = "learning_progress"
    __table_args__ = (UniqueConstraint("user_id", "module_slug"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    module_slug: Mapped[str] = mapped_column(String(80), index=True)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    score: Mapped[int] = mapped_column(Integer, default=0)
    total_questions: Mapped[int] = mapped_column(Integer, default=0)
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class AllergyPassport(Base):
    __tablename__ = "allergy_passports"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    preferred_language: Mapped[str] = mapped_column(String(10), default="en")
    custom_notes: Mapped[str] = mapped_column(Text, default="")
    emergency_contact: Mapped[str] = mapped_column(String(200), default="")
    consent_given: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PassportShareToken(Base):
    __tablename__ = "passport_share_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    passport_id: Mapped[int] = mapped_column(ForeignKey("allergy_passports.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    label: Mapped[str] = mapped_column(String(120), default="")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    access_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CommunityCorrection(TimestampMixin, Base):
    __tablename__ = "community_corrections"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    target_type: Mapped[str] = mapped_column(String(40), index=True)  # ingredient | dish | alias | translation | product
    target_slug: Mapped[str] = mapped_column(String(120), default="", index=True)
    correction_kind: Mapped[str] = mapped_column(String(60))
    proposed_value: Mapped[dict] = mapped_column(JSON, default=dict)
    existing_value: Mapped[dict] = mapped_column(JSON, default=dict)
    evidence_url: Mapped[str] = mapped_column(Text, default="")
    note: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True)  # pending | approved | rejected | needs_info
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    reviewer_note: Mapped[str] = mapped_column(Text, default="")
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AllergenAwarenessCard(Base):
    __tablename__ = "allergen_awareness_cards"

    id: Mapped[int] = mapped_column(primary_key=True)
    allergen_code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    name_en: Mapped[str] = mapped_column(String(120))
    name_mr: Mapped[str] = mapped_column(String(120), default="")
    name_hi: Mapped[str] = mapped_column(String(120), default="")
    alternative_names: Mapped[list] = mapped_column(JSON, default=list)
    indian_food_examples: Mapped[list] = mapped_column(JSON, default=list)
    packaged_examples: Mapped[list] = mapped_column(JSON, default=list)
    label_terminology: Mapped[list] = mapped_column(JSON, default=list)
    hidden_sources: Mapped[list] = mapped_column(JSON, default=list)
    sources: Mapped[list] = mapped_column(JSON, default=list)
    verification_status: Mapped[str] = mapped_column(String(30), default="unverified")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
