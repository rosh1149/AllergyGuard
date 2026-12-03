"""Knowledge Reviewer endpoints: technical verification, evidence inspection, and recommendations.
Reviewers CANNOT publish global knowledge, perform final admin approvals, or manage user roles.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select, update

from app.api.deps import DB, CurrentAdmin, CurrentReviewer
from app.community.service import admin_user_ids, create_notification, write_audit_log
from app.models import (
    CommunityContribution,
    CommunityReport,
    CommunityReportStatus,
    ContributionStatus,
    KnowledgeProposal,
    MenuItem,
    ProposalStatus,
    Restaurant,
    ReviewItem,
    ReviewStatus,
    User,
    UserRole,
)
from app.models.common import utcnow

router = APIRouter(tags=["knowledge-reviewer"])


class ReviewerRecommendationIn(BaseModel):
    recommendation: str = Field(pattern="^(recommend_approve|recommend_reject|needs_evidence|return_for_correction)$")
    notes: str = Field(min_length=3, max_length=2000)


@router.get("/reviewer/tasks")
def list_reviewer_tasks(
    reviewer: CurrentReviewer,
    db: DB,
    status_filter: str = Query(default="pending"),  # pending | completed | all
) -> dict[str, Any]:
    proposals = db.scalars(select(KnowledgeProposal).order_by(KnowledgeProposal.created_at.desc())).all()
    reports = db.scalars(select(CommunityReport).order_by(CommunityReport.created_at.desc())).all()
    contributions = db.scalars(select(CommunityContribution).order_by(CommunityContribution.created_at.desc())).all()
    review_items = db.scalars(select(ReviewItem).where(ReviewItem.status == ReviewStatus.open.value).order_by(ReviewItem.last_seen.desc())).all()

    prop_out = []
    for p in proposals:
        is_pending = p.status == ProposalStatus.pending
        is_completed = p.status in (ProposalStatus.reviewed, ProposalStatus.approved, ProposalStatus.rejected)
        if status_filter == "pending" and not is_pending:
            continue
        if status_filter == "completed" and not is_completed:
            continue
        prop_out.append({
            "id": p.id,
            "kind": p.kind.value,
            "payload": p.payload,
            "reason": p.reason,
            "source": p.source,
            "status": p.status.value,
            "reviewer_recommendation": p.reviewer_recommendation,
            "reviewer_notes": p.reviewer_notes,
            "created_at": p.created_at.isoformat() if p.created_at else None,
        })

    rep_out = []
    for r in reports:
        is_pending = r.status in (
            CommunityReportStatus.SUBMITTED.value,
            CommunityReportStatus.UNDER_REVIEW.value,
            CommunityReportStatus.CORRECTION_PROPOSED.value,
            CommunityReportStatus.DISPUTED.value,
        )
        is_completed = r.status in (
            CommunityReportStatus.EXPERT_REVIEWED.value,
            CommunityReportStatus.APPROVED.value,
            CommunityReportStatus.REJECTED.value,
            CommunityReportStatus.RESOLVED.value,
        )
        if status_filter == "pending" and not is_pending:
            continue
        if status_filter == "completed" and not is_completed:
            continue
        rest = db.get(Restaurant, r.restaurant_id)
        item = db.get(MenuItem, r.menu_item_id)
        rep_out.append({
            "id": r.id,
            "restaurant_name": rest.name if rest else "",
            "dish_name": item.name if item else "",
            "category": r.category,
            "status": r.status,
            "experience_summary": r.experience_summary,
            "proposed_ingredients": r.proposed_ingredients,
            "proposed_allergens": r.proposed_allergens,
            "proposed_change_note": r.proposed_change_note,
            "reviewer_recommendation": r.reviewer_recommendation,
            "reviewer_notes": r.reviewer_notes,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        })

    contrib_out = []
    for c in contributions:
        is_pending = c.status in (
            ContributionStatus.SUBMITTED.value,
            ContributionStatus.UNDER_REVIEW.value,
            ContributionStatus.COMMUNITY_CONFIRMED.value,
            ContributionStatus.DISPUTED.value,
        )
        is_completed = c.status in (
            ContributionStatus.EXPERT_REVIEWED.value,
            ContributionStatus.ADMIN_APPROVED.value,
            ContributionStatus.REJECTED.value,
        )
        if status_filter == "pending" and not is_pending:
            continue
        if status_filter == "completed" and not is_completed:
            continue
        contrib_out.append({
            "id": c.id,
            "ingredient_name": c.ingredient_name,
            "normalized_concept": c.normalized_concept,
            "detected_allergen": c.detected_allergen,
            "product_name": c.product_name,
            "brand": c.brand,
            "dish_name": c.dish_name,
            "evidence_source": c.evidence_source,
            "label_details": c.label_details,
            "status": c.status,
            "confirmation_count": c.confirmation_count,
            "dispute_count": c.dispute_count,
            "reviewer_recommendation": c.reviewer_recommendation,
            "reviewer_notes": c.reviewer_notes,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        })

    return {
        "proposals": prop_out,
        "reports": rep_out,
        "contributions": contrib_out,
        "uncertain_matches": [
            {"id": ri.id, "kind": ri.kind, "key": ri.key, "summary": ri.summary, "occurrences": ri.occurrences}
            for ri in review_items[:20]
        ],
    }


@router.post("/reviewer/proposals/{proposal_id}/recommend")
def recommend_proposal(proposal_id: int, data: ReviewerRecommendationIn, reviewer: CurrentReviewer, db: DB) -> dict[str, Any]:
    p = db.get(KnowledgeProposal, proposal_id)
    if p is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Proposal not found.")
    if p.status in (ProposalStatus.approved, ProposalStatus.rejected):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Final decision has already been made.")
    if p.proposed_by_id == reviewer.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You cannot review your own proposal.")

    res = db.execute(
        update(KnowledgeProposal)
        .where(
            KnowledgeProposal.id == proposal_id,
            KnowledgeProposal.status == ProposalStatus.pending,
        )
        .values(
            reviewer_recommendation=data.recommendation,
            reviewer_notes=data.notes,
            reviewed_by_id=reviewer.id,
            reviewed_at=utcnow(),
            status=ProposalStatus.reviewed,
        )
    )
    if res.rowcount == 0:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Proposal has already been reviewed or finalized.")
    db.refresh(p)

    write_audit_log(
        db,
        actor=reviewer,
        action=f"reviewer_proposal_{data.recommendation}",
        entity_type="knowledge_proposal",
        entity_id=p.id,
        new_value={"status": p.status.value, "recommendation": data.recommendation},
        reason=data.notes,
        approval_status="EXPERT_REVIEWED",
    )
    for uid in admin_user_ids(db):
        create_notification(
            db,
            user_id=uid,
            event_type="REVIEWER_RECOMMENDATION_READY",
            title=f"Proposal #{p.id} reviewed",
            message=f"Recommendation: {data.recommendation}. Ready for final admin decision.",
            link_url="/admin",
            entity_type="knowledge_proposal",
            entity_id=p.id,
            category="moderation",
        )
    db.commit()
    return {"id": p.id, "status": p.status.value, "reviewer_recommendation": p.reviewer_recommendation}


@router.post("/reviewer/reports/{report_id}/recommend")
def recommend_report(report_id: int, data: ReviewerRecommendationIn, reviewer: CurrentReviewer, db: DB) -> dict[str, Any]:
    r = db.get(CommunityReport, report_id)
    if r is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found.")
    if r.status in (CommunityReportStatus.APPROVED.value, CommunityReportStatus.REJECTED.value, CommunityReportStatus.RESOLVED.value):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Report already finalized.")

    res = db.execute(
        update(CommunityReport)
        .where(
            CommunityReport.id == report_id,
            CommunityReport.status.in_([
                CommunityReportStatus.SUBMITTED.value,
                CommunityReportStatus.UNDER_REVIEW.value,
                CommunityReportStatus.CORRECTION_PROPOSED.value,
                CommunityReportStatus.DISPUTED.value,
            ]),
        )
        .values(
            reviewer_recommendation=data.recommendation,
            reviewer_notes=data.notes,
            reviewed_by_id=reviewer.id,
            reviewed_at=utcnow(),
            status=CommunityReportStatus.EXPERT_REVIEWED.value,
        )
    )
    if res.rowcount == 0:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Report has already been reviewed or finalized.")
    db.refresh(r)

    write_audit_log(
        db,
        actor=reviewer,
        action=f"reviewer_report_{data.recommendation}",
        entity_type="community_report",
        entity_id=r.id,
        restaurant_id=r.restaurant_id,
        new_value={"status": r.status, "recommendation": data.recommendation},
        reason=data.notes,
        approval_status=r.status,
    )
    for uid in admin_user_ids(db):
        create_notification(
            db,
            user_id=uid,
            event_type="REVIEWER_RECOMMENDATION_READY",
            title=f"Report #{r.id} reviewed",
            message=f"Recommendation: {data.recommendation}. Ready for final admin decision.",
            link_url="/admin",
            entity_type="community_report",
            entity_id=r.id,
            category="moderation",
        )
    db.commit()
    return {"id": r.id, "status": r.status, "reviewer_recommendation": r.reviewer_recommendation}


@router.post("/reviewer/contributions/{contribution_id}/recommend")
def recommend_contribution(contribution_id: int, data: ReviewerRecommendationIn, reviewer: CurrentReviewer, db: DB) -> dict[str, Any]:
    c = db.get(CommunityContribution, contribution_id)
    if c is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contribution not found.")
    if c.status in (ContributionStatus.ADMIN_APPROVED.value, ContributionStatus.REJECTED.value, ContributionStatus.WITHDRAWN.value):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Contribution already finalized.")

    res = db.execute(
        update(CommunityContribution)
        .where(
            CommunityContribution.id == contribution_id,
            CommunityContribution.status.in_([
                ContributionStatus.SUBMITTED.value,
                ContributionStatus.UNDER_REVIEW.value,
                ContributionStatus.COMMUNITY_CONFIRMED.value,
                ContributionStatus.DISPUTED.value,
            ]),
        )
        .values(
            reviewer_recommendation=data.recommendation,
            reviewer_notes=data.notes,
            reviewed_by_id=reviewer.id,
            reviewed_at=utcnow(),
            status=ContributionStatus.EXPERT_REVIEWED.value,
        )
    )
    if res.rowcount == 0:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Contribution has already been reviewed or finalized.")
    db.refresh(c)

    write_audit_log(
        db,
        actor=reviewer,
        action=f"reviewer_contribution_{data.recommendation}",
        entity_type="community_contribution",
        entity_id=c.id,
        new_value={"status": c.status, "recommendation": data.recommendation},
        reason=data.notes,
        approval_status=c.status,
    )
    for uid in admin_user_ids(db):
        create_notification(
            db,
            user_id=uid,
            event_type="REVIEWER_RECOMMENDATION_READY",
            title=f"Community finding #{c.id} reviewed",
            message=f"Recommendation: {data.recommendation}. Ready for final admin decision.",
            link_url="/admin",
            entity_type="community_contribution",
            entity_id=c.id,
            category="moderation",
        )
    db.commit()
    return {"id": c.id, "status": c.status, "reviewer_recommendation": c.reviewer_recommendation}


# ---------- Admin-only User Role Management (Reviewers get 403) ----------


class RoleUpdateIn(BaseModel):
    role: UserRole


@router.get("/admin/users")
def admin_list_users(_: CurrentAdmin, db: DB) -> list[dict[str, Any]]:
    users = db.scalars(select(User).order_by(User.id)).all()
    return [
        {"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role.value, "is_active": u.is_active}
        for u in users
    ]


@router.patch("/admin/users/{user_id}/role")
def admin_update_user_role(user_id: int, data: RoleUpdateIn, admin: CurrentAdmin, db: DB) -> dict[str, Any]:
    u = db.get(User, user_id)
    if u is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")
    prev = u.role.value
    u.role = data.role
    write_audit_log(
        db,
        actor=admin,
        action="admin_user_role_updated",
        entity_type="user",
        entity_id=u.id,
        previous_value={"role": prev},
        new_value={"role": u.role.value},
        reason="Admin updated user role",
        approval_status="APPROVED",
    )
    db.commit()
    return {"id": u.id, "email": u.email, "role": u.role.value}
