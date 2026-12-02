"""Workflow B: Community Allergy Knowledge Sharing endpoints.
Completely independent from Workflow A (Restaurant Feedback & Allergy Alerts) and Suggestions.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import DB, CurrentAdmin, CurrentCustomer, CurrentUser
from app.community.service import admin_user_ids, create_notification, write_audit_log
from app.images.discovery import normalize_ingredient_name
from app.models import (
    Branch,
    CommunityConfirmation,
    CommunityContribution,
    ContributionStatus,
    Restaurant,
    User,
    UserRole,
)
from app.models.common import utcnow

router = APIRouter(tags=["community-knowledge-sharing"])


class ContributionIn(BaseModel):
    source_kind: str = Field(pattern="^(packaged|restaurant|text|ingredient)$")
    ingredient_name: str = Field(min_length=2, max_length=200)
    detected_allergen: str = Field(default="", max_length=100)
    product_name: str = Field(default="", max_length=200)
    brand: str = Field(default="", max_length=200)
    product_variant: str = Field(default="", max_length=200)
    restaurant_id: int | None = None
    branch_id: int | None = None
    dish_name: str = Field(default="", max_length=200)
    evidence_source: str = Field(default="manual", pattern="^(ocr|manual|label|menu)$")
    observation_date: datetime | None = None
    label_details: str = Field(default="", max_length=2000)
    anonymous_display: bool = True
    user_confirmed_accuracy: bool
    consent_to_share: bool


class ContributionUpdateIn(BaseModel):
    label_details: str = Field(min_length=2, max_length=2000)
    detected_allergen: str = Field(default="", max_length=100)


class ContributionReactIn(BaseModel):
    kind: str = Field(pattern="^(confirm|dispute|outdated)$")
    note: str = Field(default="", max_length=500)


class AdminContributionModerateIn(BaseModel):
    decision: str = Field(pattern="^(approve|reject|return_for_review)$")
    notes: str = Field(min_length=3, max_length=2000)


def _serialize_contrib(db: Session, c: CommunityContribution, *, include_reviewer: bool = False) -> dict[str, Any]:
    rest = db.get(Restaurant, c.restaurant_id) if c.restaurant_id else None
    branch = db.get(Branch, c.branch_id) if c.branch_id else None
    return {
        "id": c.id,
        "display_author": "Anonymous community member" if c.anonymous_display else c.display_alias,
        "source_kind": c.source_kind,
        "normalized_concept": c.normalized_concept,
        "ingredient_name": c.ingredient_name,
        "detected_allergen": c.detected_allergen,
        "product_name": c.product_name,
        "brand": c.brand,
        "product_variant": c.product_variant,
        "restaurant_id": c.restaurant_id,
        "restaurant_name": rest.name if rest else "",
        "branch_id": c.branch_id,
        "branch_name": branch.name if branch else "",
        "dish_name": c.dish_name,
        "evidence_source": c.evidence_source,
        "observation_date": c.observation_date.isoformat() if c.observation_date else None,
        "label_details": c.label_details,
        "status": c.status,
        "confirmation_count": c.confirmation_count,
        "dispute_count": c.dispute_count,
        "reviewer_recommendation": c.reviewer_recommendation if include_reviewer else "",
        "reviewer_notes": c.reviewer_notes if include_reviewer else "",
        "admin_decision_notes": c.admin_decision_notes,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
    }


@router.post("/community/contributions", status_code=status.HTTP_201_CREATED)
def create_contribution(data: ContributionIn, user: CurrentCustomer, db: DB) -> dict[str, Any]:
    if not data.consent_to_share or not data.user_confirmed_accuracy:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Please confirm accuracy and consent to share before submitting.",
        )
    canonical, _, _, _ = normalize_ingredient_name(data.ingredient_name, db)
    first_name = (user.full_name or "Member").split(" ")[0]
    alias = f"{first_name} (#{user.id})"

    c = CommunityContribution(
        contributor_id=user.id,
        anonymous_display=data.anonymous_display,
        display_alias=alias[:80],
        source_kind=data.source_kind,
        normalized_concept=canonical or data.ingredient_name.strip().lower(),
        ingredient_name=data.ingredient_name.strip(),
        detected_allergen=data.detected_allergen.strip().lower(),
        product_name=data.product_name.strip(),
        brand=data.brand.strip(),
        product_variant=data.product_variant.strip(),
        restaurant_id=data.restaurant_id,
        branch_id=data.branch_id,
        dish_name=data.dish_name.strip(),
        evidence_source=data.evidence_source,
        observation_date=data.observation_date or utcnow(),
        label_details=data.label_details.strip(),
        user_confirmed_accuracy=data.user_confirmed_accuracy,
        consent_to_share=data.consent_to_share,
        status=ContributionStatus.SUBMITTED.value,
    )
    db.add(c)
    db.flush()

    write_audit_log(
        db,
        actor=user,
        action="community_contribution_submitted",
        entity_type="community_contribution",
        entity_id=c.id,
        restaurant_id=c.restaurant_id,
        new_value={"normalized_concept": c.normalized_concept, "status": c.status},
    )
    rev_ids = set(db.scalars(select(User.id).where(User.role == UserRole.reviewer, User.is_active.is_(True))).all())
    for uid in rev_ids | admin_user_ids(db):
        create_notification(
            db,
            user_id=uid,
            event_type="COMMUNITY_CONTRIBUTION_SUBMITTED",
            title=f"New community finding: {c.ingredient_name}",
            message=f"Shared from {c.evidence_source} check ({c.source_kind}).",
            link_url="/reviewer",
            entity_type="community_contribution",
            entity_id=c.id,
            category="moderation",
        )
    db.commit()
    db.refresh(c)
    return _serialize_contrib(db, c)


@router.get("/community/contributions/mine")
def my_contributions(user: CurrentCustomer, db: DB) -> dict[str, Any]:
    rows = db.scalars(
        select(CommunityContribution)
        .where(CommunityContribution.contributor_id == user.id)
        .order_by(CommunityContribution.created_at.desc())
    ).all()
    return {"items": [_serialize_contrib(db, c, include_reviewer=True) for c in rows]}


@router.get("/community/contributions/match")
def match_contributions(
    _: CurrentUser,
    db: DB,
    ingredient: str = "",
    brand: str = "",
    product_variant: str = "",
    restaurant_id: int | None = None,
    branch_id: int | None = None,
    dish_name: str = "",
) -> dict[str, Any]:
    """Find relevant community findings without merging distinct concepts (e.g. peanut != tree_nuts)
    or mixing product variants or restaurant branches."""
    canonical = ""
    if ingredient.strip():
        canonical, _, _, _ = normalize_ingredient_name(ingredient, db)

    rows = db.scalars(
        select(CommunityContribution)
        .where(
            CommunityContribution.consent_to_share.is_(True),
            CommunityContribution.status != ContributionStatus.WITHDRAWN.value,
            CommunityContribution.status != ContributionStatus.REJECTED.value,
        )
        .order_by(CommunityContribution.created_at.desc())
    ).all()

    matches = []
    for c in rows:
        if canonical and c.normalized_concept != canonical:
            continue
        if brand.strip() and c.brand and c.brand.lower() != brand.strip().lower():
            continue
        if product_variant.strip() and c.product_variant and c.product_variant.lower() != product_variant.strip().lower():
            continue
        if restaurant_id is not None and c.restaurant_id != restaurant_id:
            continue
        if dish_name.strip() and c.dish_name and dish_name.strip().lower() not in c.dish_name.lower():
            continue

        branch_exact = (branch_id is None) or (c.branch_id == branch_id)
        item = _serialize_contrib(db, c)
        item["exact_branch_match"] = branch_exact
        item["has_conflict"] = c.dispute_count > 0 or c.status in (ContributionStatus.DISPUTED.value, ContributionStatus.OUTDATED.value)
        matches.append(item)

    return {"items": matches[:30]}


@router.get("/community/contributions/{contribution_id}")
def get_contribution(contribution_id: int, user: CurrentUser, db: DB) -> dict[str, Any]:
    c = db.get(CommunityContribution, contribution_id)
    if c is None or (c.status == ContributionStatus.WITHDRAWN.value and c.contributor_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contribution not found.")
    return _serialize_contrib(db, c, include_reviewer=user.role in (UserRole.reviewer, UserRole.admin))


@router.patch("/community/contributions/{contribution_id}")
def edit_my_contribution(contribution_id: int, data: ContributionUpdateIn, user: CurrentCustomer, db: DB) -> dict[str, Any]:
    c = db.get(CommunityContribution, contribution_id)
    if c is None or c.contributor_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contribution not found.")
    if c.status in (ContributionStatus.ADMIN_APPROVED.value, ContributionStatus.WITHDRAWN.value):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This contribution can no longer be edited.")
    c.label_details = data.label_details.strip()
    if data.detected_allergen:
        c.detected_allergen = data.detected_allergen.strip().lower()
    db.commit()
    db.refresh(c)
    return _serialize_contrib(db, c)


@router.post("/community/contributions/{contribution_id}/withdraw")
def withdraw_contribution(contribution_id: int, user: CurrentCustomer, db: DB) -> dict[str, Any]:
    c = db.get(CommunityContribution, contribution_id)
    if c is None or c.contributor_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contribution not found.")
    c.status = ContributionStatus.WITHDRAWN.value
    c.consent_to_share = False
    write_audit_log(
        db,
        actor=user,
        action="community_contribution_withdrawn",
        entity_type="community_contribution",
        entity_id=c.id,
        new_value={"status": c.status},
    )
    db.commit()
    return _serialize_contrib(db, c)


@router.post("/community/contributions/{contribution_id}/react")
def react_to_contribution(contribution_id: int, data: ContributionReactIn, user: CurrentUser, db: DB) -> dict[str, Any]:
    c = db.get(CommunityContribution, contribution_id)
    if c is None or c.status == ContributionStatus.WITHDRAWN.value:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contribution not found.")
    existing = db.scalar(
        select(CommunityConfirmation).where(
            CommunityConfirmation.contribution_id == c.id,
            CommunityConfirmation.user_id == user.id,
            CommunityConfirmation.kind == data.kind,
        )
    )
    if existing is None:
        db.add(CommunityConfirmation(contribution_id=c.id, user_id=user.id, kind=data.kind, note=data.note))
        if data.kind == "confirm":
            c.confirmation_count += 1
            # Community confirmation increases visibility; NEVER becomes ADMIN_APPROVED automatically.
            if c.status == ContributionStatus.SUBMITTED.value:
                c.status = ContributionStatus.COMMUNITY_CONFIRMED.value
        elif data.kind == "dispute":
            c.dispute_count += 1
            c.status = ContributionStatus.DISPUTED.value
        elif data.kind == "outdated":
            c.dispute_count += 1
            c.status = ContributionStatus.OUTDATED.value
        db.commit()
        db.refresh(c)
    return _serialize_contrib(db, c)


@router.post("/community/admin/contributions/{contribution_id}/moderate")
def admin_moderate_contribution(
    contribution_id: int, data: AdminContributionModerateIn, admin: CurrentAdmin, db: DB
) -> dict[str, Any]:
    c = db.get(CommunityContribution, contribution_id)
    if c is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contribution not found.")
    if data.decision == "approve":
        if c.reviewed_by_id is None and c.status != ContributionStatus.EXPERT_REVIEWED.value:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "A Knowledge Reviewer must verify this finding before final admin approval.",
            )
        if c.reviewed_by_id == admin.id:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                "You cannot give final approval to your own review recommendation.",
            )
        c.status = ContributionStatus.ADMIN_APPROVED.value
    elif data.decision == "reject":
        c.status = ContributionStatus.REJECTED.value
    else:
        c.status = ContributionStatus.UNDER_REVIEW.value

    c.admin_decision_notes = data.notes
    c.decided_by_id = admin.id
    c.decided_at = utcnow()
    write_audit_log(
        db,
        actor=admin,
        action=f"admin_contribution_{data.decision}",
        entity_type="community_contribution",
        entity_id=c.id,
        new_value={"status": c.status},
        reason=data.notes,
        approval_status=c.status,
    )
    if c.contributor_id:
        create_notification(
            db,
            user_id=c.contributor_id,
            event_type="CONTRIBUTION_DECISION",
            title=f"Update on your shared finding: {c.ingredient_name}",
            message=f"Status: {c.status}. {data.notes[:160]}",
            link_url=f"/community/share/{c.id}",
            entity_type="community_contribution",
            entity_id=c.id,
            category="report",
        )
    db.commit()
    db.refresh(c)
    return _serialize_contrib(db, c, include_reviewer=True)
