"""Real PostgreSQL concurrency tests for atomic reviewer transitions."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import func, select

from app.core.security import create_access_token, hash_password
from app.db.session import SessionLocal
from app.models import (
    AuditRecord,
    Branch,
    CommunityContribution,
    CommunityReport,
    CommunityReportStatus,
    ContributionStatus,
    KnowledgeProposal,
    MenuItem,
    Notification,
    ProposalKind,
    ProposalStatus,
    Restaurant,
    User,
    UserRole,
)
from tests.helpers import auth


def _setup_reviewer_targets():
    with SessionLocal() as db:
        admin = db.scalar(select(User).where(User.role == UserRole.admin))
        reviewer = db.scalar(select(User).where(User.role == UserRole.reviewer))
        if reviewer is None:
            reviewer = User(
                email="conc_reviewer@example.com",
                password_hash=hash_password("Passw0rd!"),
                full_name="Conc Reviewer",
                role=UserRole.reviewer,
            )
            db.add(reviewer)
            db.flush()

        cust = db.scalar(select(User).where(User.role == UserRole.customer))
        rest = db.scalar(select(Restaurant))
        item = db.scalar(select(MenuItem))

        prop = KnowledgeProposal(
            kind=ProposalKind.allergen_term,
            payload={"allergen_code": "milk", "term": "conc_khoya", "kind": "synonym"},
            reason="Concurrency test proposal",
            source="test",
            status=ProposalStatus.pending,
            proposed_by_id=admin.id,
        )
        rep = CommunityReport(
            restaurant_id=rest.id,
            branch_id=db.scalar(select(Branch.id).where(Branch.restaurant_id == rest.id)),
            menu_item_id=item.id,
            customer_id=cust.id,
            category="cross_contact_unclear",
            status=CommunityReportStatus.SUBMITTED.value,
            experience_summary="Concurrency test report for reviewer transition.",
            consent_accepted=True,
        )
        contrib = CommunityContribution(
            contributor_id=cust.id,
            source_kind="packaged",
            normalized_concept="cashew",
            ingredient_name="kaju",
            detected_allergen="tree_nuts",
            status=ContributionStatus.SUBMITTED.value,
        )
        db.add_all([prop, rep, contrib])
        db.commit()
        db.refresh(prop)
        db.refresh(rep)
        db.refresh(contrib)
        tok = create_access_token(reviewer.id, reviewer.role.value)
        return auth(tok), prop.id, rep.id, contrib.id


def test_concurrent_reviewer_recommendations_are_atomic(client):
    rev_headers, prop_id, rep_id, contrib_id = _setup_reviewer_targets()
    payload = {"recommendation": "recommend_approve", "notes": "Verified concurrently."}

    def _fire(url: str) -> int:
        return client.post(url, headers=rev_headers, json=payload).status_code

    for url, entity_type, entity_id in (
        (f"/api/reviewer/proposals/{prop_id}/recommend", "knowledge_proposal", prop_id),
        (f"/api/reviewer/reports/{rep_id}/recommend", "community_report", rep_id),
        (f"/api/reviewer/contributions/{contrib_id}/recommend", "community_contribution", contrib_id),
    ):
        with ThreadPoolExecutor(max_workers=4) as pool:
            statuses = list(pool.map(_fire, [url] * 4))
        assert statuses.count(200) == 1, f"{url} statuses={statuses}"
        assert statuses.count(409) == 3, f"{url} statuses={statuses}"

        with SessionLocal() as db:
            audits = db.scalar(
                select(func.count(AuditRecord.id)).where(
                    AuditRecord.entity_type == entity_type,
                    AuditRecord.entity_id == entity_id,
                )
            )
            notifs = db.scalar(
                select(func.count(Notification.id)).where(
                    Notification.entity_type == entity_type,
                    Notification.entity_id == entity_id,
                    Notification.event_type == "REVIEWER_RECOMMENDATION_READY",
                )
            )
            admin_cnt = db.scalar(select(func.count(User.id)).where(User.role == UserRole.admin, User.is_active.is_(True)))
            assert audits == 1
            assert notifs == admin_cnt
