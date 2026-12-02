"""AllergyGuard Community Intelligence models:
- CommunityReport (9-state moderation lifecycle, privacy/consent, duplicate guard)
- RestaurantReportResponse (preserved separately from customer submission)
- ModerationDecision (admin verification/moderation actions)
- Notification & NotificationPreference
- UserRestaurantFollow & UserDishFollow
- DomainEvent (transactional event log for WebSocket sync)
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import TimestampMixin, utcnow


class CommunityReportStatus(str, enum.Enum):
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    RESTAURANT_RESPONDED = "RESTAURANT_RESPONDED"
    CORRECTION_PROPOSED = "CORRECTION_PROPOSED"
    EXPERT_REVIEWED = "EXPERT_REVIEWED"
    ADMIN_REVIEW_REQUIRED = "ADMIN_REVIEW_REQUIRED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    DISPUTED = "DISPUTED"
    RESOLVED = "RESOLVED"


VALID_REPORT_TRANSITIONS: dict[CommunityReportStatus, set[CommunityReportStatus]] = {
    CommunityReportStatus.SUBMITTED: {
        CommunityReportStatus.UNDER_REVIEW,
        CommunityReportStatus.RESTAURANT_RESPONDED,
        CommunityReportStatus.CORRECTION_PROPOSED,
        CommunityReportStatus.ADMIN_REVIEW_REQUIRED,
        CommunityReportStatus.DISPUTED,
        CommunityReportStatus.REJECTED,
    },
    CommunityReportStatus.UNDER_REVIEW: {
        CommunityReportStatus.RESTAURANT_RESPONDED,
        CommunityReportStatus.CORRECTION_PROPOSED,
        CommunityReportStatus.ADMIN_REVIEW_REQUIRED,
        CommunityReportStatus.DISPUTED,
        CommunityReportStatus.APPROVED,
        CommunityReportStatus.REJECTED,
        CommunityReportStatus.RESOLVED,
    },
    CommunityReportStatus.RESTAURANT_RESPONDED: {
        CommunityReportStatus.CORRECTION_PROPOSED,
        CommunityReportStatus.ADMIN_REVIEW_REQUIRED,
        CommunityReportStatus.DISPUTED,
        CommunityReportStatus.APPROVED,
        CommunityReportStatus.REJECTED,
        CommunityReportStatus.RESOLVED,
    },
    CommunityReportStatus.CORRECTION_PROPOSED: {
        CommunityReportStatus.EXPERT_REVIEWED,
        CommunityReportStatus.ADMIN_REVIEW_REQUIRED,
        CommunityReportStatus.APPROVED,
        CommunityReportStatus.REJECTED,
        CommunityReportStatus.DISPUTED,
    },
    CommunityReportStatus.EXPERT_REVIEWED: {
        CommunityReportStatus.ADMIN_REVIEW_REQUIRED,
        CommunityReportStatus.UNDER_REVIEW,
        CommunityReportStatus.APPROVED,
        CommunityReportStatus.REJECTED,
        CommunityReportStatus.DISPUTED,
        CommunityReportStatus.RESOLVED,
    },
    CommunityReportStatus.ADMIN_REVIEW_REQUIRED: {
        CommunityReportStatus.APPROVED,
        CommunityReportStatus.REJECTED,
        CommunityReportStatus.DISPUTED,
        CommunityReportStatus.UNDER_REVIEW,
        CommunityReportStatus.RESOLVED,
    },
    CommunityReportStatus.DISPUTED: {
        CommunityReportStatus.ADMIN_REVIEW_REQUIRED,
        CommunityReportStatus.UNDER_REVIEW,
        CommunityReportStatus.APPROVED,
        CommunityReportStatus.REJECTED,
        CommunityReportStatus.RESOLVED,
    },
    CommunityReportStatus.APPROVED: {
        CommunityReportStatus.RESOLVED,
    },
    CommunityReportStatus.REJECTED: {
        CommunityReportStatus.ADMIN_REVIEW_REQUIRED,
        CommunityReportStatus.RESOLVED,
    },
    CommunityReportStatus.RESOLVED: set(),
}


class CommunityReportCategory(str, enum.Enum):
    missing_ingredient = "missing_ingredient"
    confirmed_ingredient = "confirmed_ingredient"
    cross_contact_unclear = "cross_contact_unclear"
    outdated_menu = "outdated_menu"
    additional_allergen_info = "additional_allergen_info"
    reaction_concern = "reaction_concern"
    info_mismatch = "info_mismatch"
    other = "other"


class CommunityReport(TimestampMixin, Base):
    __tablename__ = "community_reports"
    __table_args__ = (
        Index("ix_community_reports_rest_status", "restaurant_id", "status"),
        Index("ix_community_reports_item_created", "menu_item_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id", ondelete="CASCADE"), index=True)
    branch_id: Mapped[int | None] = mapped_column(ForeignKey("branches.id", ondelete="SET NULL"), index=True)
    menu_item_id: Mapped[int] = mapped_column(ForeignKey("menu_items.id", ondelete="CASCADE"), index=True)
    recipe_version_id: Mapped[int | None] = mapped_column(ForeignKey("recipe_versions.id", ondelete="SET NULL"))
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)

    category: Mapped[str] = mapped_column(String(50), index=True)
    status: Mapped[str] = mapped_column(
        String(40), default=CommunityReportStatus.SUBMITTED.value, index=True
    )
    visit_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    order_details: Mapped[str] = mapped_column(Text, default="")
    relevant_allergens: Mapped[list[str]] = mapped_column(JSON, default=list)
    disclosed_ingredients: Mapped[str] = mapped_column(Text, default="")
    cross_contact_discussed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    experience_summary: Mapped[str] = mapped_column(Text, default="")
    written_feedback: Mapped[str] = mapped_column(Text, default="")
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)

    evidence_filename: Mapped[str] = mapped_column(String(255), default="")
    evidence_mime: Mapped[str] = mapped_column(String(100), default="")
    evidence_size: Mapped[int | None] = mapped_column(Integer, nullable=True)

    is_public: Mapped[bool] = mapped_column(Boolean, default=True)
    share_allergen_context: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_accepted: Mapped[bool] = mapped_column(Boolean, default=True)

    is_flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    flag_reason: Mapped[str] = mapped_column(Text, default="")
    submission_hash: Mapped[str] = mapped_column(String(64), default="", index=True)

    # Restaurant-proposed correction snapshot (kept separate until Admin approves)
    proposed_ingredients: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    proposed_allergens: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    proposed_cross_contact: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    proposed_change_note: Mapped[str] = mapped_column(Text, default="")

    reviewer_recommendation: Mapped[str] = mapped_column(String(30), default="", server_default="")
    reviewer_notes: Mapped[str] = mapped_column(Text, default="", server_default="")
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    responses: Mapped[list["RestaurantReportResponse"]] = relationship(
        back_populates="report", cascade="all, delete-orphan", order_by="RestaurantReportResponse.created_at"
    )
    moderation_decisions: Mapped[list["ModerationDecision"]] = relationship(
        back_populates="report", cascade="all, delete-orphan", order_by="ModerationDecision.created_at"
    )


class RestaurantReportResponse(Base):
    __tablename__ = "restaurant_report_responses"

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("community_reports.id", ondelete="CASCADE"), index=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id", ondelete="CASCADE"), index=True)
    responder_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    # respond | confirm_ingredient | propose_correction | clarify_cross_contact | dispute
    action_type: Mapped[str] = mapped_column(String(40))
    response_text: Mapped[str] = mapped_column(Text, default="")
    proposed_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    report: Mapped[CommunityReport] = relationship(back_populates="responses")


class ModerationDecision(Base):
    __tablename__ = "moderation_decisions"

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("community_reports.id", ondelete="CASCADE"), index=True)
    admin_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    # approve | reject | request_info | escalate_dispute | flag | resolve
    decision: Mapped[str] = mapped_column(String(40))
    previous_status: Mapped[str] = mapped_column(String(40))
    new_status: Mapped[str] = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text, default="")
    applied_recipe_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("recipe_versions.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    report: Mapped[CommunityReport] = relationship(back_populates="moderation_decisions")


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_unread", "user_id", "is_read", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    event_type: Mapped[str] = mapped_column(String(80), index=True)
    title: Mapped[str] = mapped_column(String(200))
    message: Mapped[str] = mapped_column(Text, default="")
    link_url: Mapped[str] = mapped_column(String(300), default="")
    entity_type: Mapped[str] = mapped_column(String(60), default="")
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"
    __table_args__ = (UniqueConstraint("user_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    in_app_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    menu_updates_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    report_updates_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    moderation_alerts_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    followed_only: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class UserRestaurantFollow(Base):
    __tablename__ = "user_restaurant_follows"
    __table_args__ = (UniqueConstraint("user_id", "restaurant_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id", ondelete="CASCADE"), index=True)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UserDishFollow(Base):
    __tablename__ = "user_dish_follows"
    __table_args__ = (UniqueConstraint("user_id", "menu_item_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    menu_item_id: Mapped[int] = mapped_column(ForeignKey("menu_items.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DomainEvent(Base):
    """Transactional domain event log used for WebSocket delivery and deduplication."""

    __tablename__ = "domain_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[str] = mapped_column(
        String(64), unique=True, default=lambda: uuid.uuid4().hex
    )
    event_type: Mapped[str] = mapped_column(String(80), index=True)
    restaurant_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    menu_item_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    report_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    actor_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actor_role: Mapped[str] = mapped_column(String(30), default="")
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class ContributionStatus(str, enum.Enum):
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    COMMUNITY_CONFIRMED = "COMMUNITY_CONFIRMED"
    EXPERT_REVIEWED = "EXPERT_REVIEWED"
    ADMIN_APPROVED = "ADMIN_APPROVED"
    REJECTED = "REJECTED"
    DISPUTED = "DISPUTED"
    OUTDATED = "OUTDATED"
    WITHDRAWN = "WITHDRAWN"


class CommunityContribution(TimestampMixin, Base):
    """Workflow B: Customer-shared allergy/ingredient finding for community discovery.
    Never automatically treated as a verified allergen fact."""

    __tablename__ = "community_contributions"
    __table_args__ = (
        Index("ix_ccontrib_concept_status", "normalized_concept", "status"),
        Index("ix_ccontrib_brand_variant", "brand", "product_variant"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    contributor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    anonymous_display: Mapped[bool] = mapped_column(Boolean, default=True)
    display_alias: Mapped[str] = mapped_column(String(80), default="Community member")

    source_kind: Mapped[str] = mapped_column(String(30))  # packaged | restaurant | text | ingredient
    normalized_concept: Mapped[str] = mapped_column(String(200), index=True)
    ingredient_name: Mapped[str] = mapped_column(String(200))
    detected_allergen: Mapped[str] = mapped_column(String(100), default="", index=True)
    product_name: Mapped[str] = mapped_column(String(200), default="")
    brand: Mapped[str] = mapped_column(String(200), default="", index=True)
    product_variant: Mapped[str] = mapped_column(String(200), default="")
    restaurant_id: Mapped[int | None] = mapped_column(ForeignKey("restaurants.id", ondelete="SET NULL"), nullable=True, index=True)
    branch_id: Mapped[int | None] = mapped_column(ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    dish_name: Mapped[str] = mapped_column(String(200), default="")
    evidence_source: Mapped[str] = mapped_column(String(50), default="manual")  # ocr | manual | label | menu
    observation_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    label_details: Mapped[str] = mapped_column(Text, default="")
    user_confirmed_accuracy: Mapped[bool] = mapped_column(Boolean, default=True)
    consent_to_share: Mapped[bool] = mapped_column(Boolean, default=True)

    status: Mapped[str] = mapped_column(String(40), default=ContributionStatus.SUBMITTED.value, index=True)
    confirmation_count: Mapped[int] = mapped_column(Integer, default=0)
    dispute_count: Mapped[int] = mapped_column(Integer, default=0)

    reviewer_recommendation: Mapped[str] = mapped_column(String(30), default="")
    reviewer_notes: Mapped[str] = mapped_column(Text, default="")
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    admin_decision_notes: Mapped[str] = mapped_column(Text, default="")
    decided_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    confirmations: Mapped[list["CommunityConfirmation"]] = relationship(
        back_populates="contribution", cascade="all, delete-orphan"
    )


class CommunityConfirmation(Base):
    __tablename__ = "community_confirmations"
    __table_args__ = (UniqueConstraint("contribution_id", "user_id", "kind"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    contribution_id: Mapped[int] = mapped_column(ForeignKey("community_contributions.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    kind: Mapped[str] = mapped_column(String(20))  # confirm | dispute | outdated
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    contribution: Mapped[CommunityContribution] = relationship(back_populates="confirmations")
