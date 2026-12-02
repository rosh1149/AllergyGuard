"""Tests for Role Separation (Reviewer vs Admin), Community Knowledge Sharing (Workflow B),
and Unicode Allergy Passport PDF Generation + Text Extraction.
"""

from __future__ import annotations

import io
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.routes.community import router as community_router
from app.api.routes.community_sharing import router as sharing_router
from app.api.routes.indian_platform import router as indian_router
from app.api.routes.knowledge import router as knowledge_router
from app.api.routes.reviewer import router as reviewer_router
from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.session import get_db
from app.models import (
    Allergen,
    AllergyPassport,
    Branch,
    CustomerAllergy,
    KnowledgeProposal,
    MenuItem,
    MenuItemStatus,
    ProposalKind,
    ProposalStatus,
    Restaurant,
    User,
    UserRole,
)
from app.services.passport_pdf import build_passport_pdf


@pytest.fixture()
def app_client():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    test_app = FastAPI()
    for r in (reviewer_router, sharing_router, community_router, knowledge_router, indian_router):
        test_app.include_router(r, prefix="/api")
    test_app.dependency_overrides[get_db] = override_get_db

    with TestingSession() as db:
        milk = Allergen(code="milk", name="Milk")
        peanut = Allergen(code="peanuts", name="Peanuts")
        db.add_all([milk, peanut])
        db.flush()

        admin = User(email="adm@t.local", password_hash=hash_password("pw"), full_name="Admin", role=UserRole.admin)
        reviewer = User(email="rev@t.local", password_hash=hash_password("pw"), full_name="Reviewer", role=UserRole.reviewer)
        cust1 = User(email="c1@t.local", password_hash=hash_password("pw"), full_name="Customer One", role=UserRole.customer)
        cust2 = User(email="c2@t.local", password_hash=hash_password("pw"), full_name="Customer Two", role=UserRole.customer)
        owner = User(email="own@t.local", password_hash=hash_password("pw"), full_name="Owner", role=UserRole.restaurant)
        db.add_all([admin, reviewer, cust1, cust2, owner])
        db.flush()

        db.add(CustomerAllergy(user_id=cust1.id, allergen_id=milk.id))
        db.add(AllergyPassport(user_id=cust1.id, preferred_language="en", custom_notes="No dairy butter.", consent_given=True))

        rest = Restaurant(name="Test Kitchen", slug="test-kitchen", cuisine="Indian")
        db.add(rest)
        db.flush()
        br = Branch(restaurant_id=rest.id, name="Main", city="Pune")
        db.add(br)
        db.flush()
        dish = MenuItem(restaurant_id=rest.id, branch_id=br.id, name="Dal Fry", status=MenuItemStatus.available)
        db.add(dish)

        prop = KnowledgeProposal(
            kind=ProposalKind.allergen_term,
            payload={"allergen_code": "milk", "term": "khoya", "kind": "synonym"},
            reason="Common Indian dairy term",
            source="test",
            status=ProposalStatus.pending,
            proposed_by_id=admin.id,
        )
        db.add(prop)
        db.commit()

        tokens = {
            "admin": create_access_token(admin.id, "admin"),
            "reviewer": create_access_token(reviewer.id, "reviewer"),
            "cust1": create_access_token(cust1.id, "customer"),
            "cust2": create_access_token(cust2.id, "customer"),
            "owner": create_access_token(owner.id, "restaurant"),
        }
        ids = {"prop": prop.id, "rest": rest.id, "br": br.id, "dish": dish.id, "admin_id": admin.id}

    with TestClient(test_app) as client:
        yield client, tokens, ids


def _h(t: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {t}"}


def test_role_separation_and_two_step_approval(app_client):
    client, tok, ids = app_client
    prop_id = ids["prop"]

    # 1. Reviewer cannot call admin-only endpoints
    assert client.post(f"/api/knowledge/proposals/{prop_id}/decision", headers=_h(tok["reviewer"]), json={"approve": True, "note": "bypass"}).status_code == 403
    assert client.get("/api/admin/users", headers=_h(tok["reviewer"])).status_code == 403
    assert client.patch(f"/api/admin/users/{ids['admin_id']}/role", headers=_h(tok["reviewer"]), json={"role": "customer"}).status_code == 403

    # 2. Customer & Owner cannot call admin or reviewer endpoints
    assert client.get("/api/reviewer/tasks", headers=_h(tok["cust1"])).status_code == 403
    assert client.post("/api/knowledge/proposals", headers=_h(tok["owner"]), json={"kind": "allergen_term", "payload": {}, "reason": "x"}).status_code == 403

    # 3. Reviewer views tasks & recommends approval
    tasks = client.get("/api/reviewer/tasks", headers=_h(tok["reviewer"]))
    assert tasks.status_code == 200
    assert len(tasks.json()["proposals"]) == 1

    rec = client.post(
        f"/api/reviewer/proposals/{prop_id}/recommend",
        headers=_h(tok["reviewer"]),
        json={"recommendation": "recommend_approve", "notes": "Verified dairy synonym."},
    )
    assert rec.status_code == 200
    assert rec.json()["status"] == "reviewed"


def test_community_sharing_workflow_b_and_self_approval_block(app_client):
    client, tok, ids = app_client

    # Customer 1 shares a finding
    c_res = client.post(
        "/api/community/contributions",
        headers=_h(tok["cust1"]),
        json={
            "source_kind": "packaged",
            "ingredient_name": "groundnuts",
            "detected_allergen": "peanuts",
            "brand": "CrunchCo",
            "product_variant": "Salted 100g",
            "evidence_source": "label",
            "label_details": "Contains groundnuts (peanuts).",
            "anonymous_display": True,
            "user_confirmed_accuracy": True,
            "consent_to_share": True,
        },
    )
    assert c_res.status_code == 201
    cid = c_res.json()["id"]
    assert c_res.json()["display_author"] == "Anonymous community member"
    assert c_res.json()["normalized_concept"] == "peanut"

    # Customer 2 discovers matching peanut finding, while tree_nuts does NOT match peanut
    m_peanut = client.get("/api/community/contributions/match?ingredient=peanut", headers=_h(tok["cust2"]))
    assert len(m_peanut.json()["items"]) == 1
    m_treenut = client.get("/api/community/contributions/match?ingredient=tree_nuts", headers=_h(tok["cust2"]))
    assert len(m_treenut.json()["items"]) == 0

    # Customer 2 confirms -> status becomes COMMUNITY_CONFIRMED, NOT ADMIN_APPROVED
    react = client.post(f"/api/community/contributions/{cid}/react", headers=_h(tok["cust2"]), json={"kind": "confirm"})
    assert react.status_code == 200
    assert react.json()["status"] == "COMMUNITY_CONFIRMED"

    # Admin cannot approve before Reviewer verifies
    premature = client.post(
        f"/api/community/admin/contributions/{cid}/moderate",
        headers=_h(tok["admin"]),
        json={"decision": "approve", "notes": "Try skipping reviewer"},
    )
    assert premature.status_code == 400

    # Reviewer verifies -> Admin approves
    rev = client.post(
        f"/api/reviewer/contributions/{cid}/recommend",
        headers=_h(tok["reviewer"]),
        json={"recommendation": "recommend_approve", "notes": "Checked label text."},
    )
    assert rev.status_code == 200

    app_res = client.post(
        f"/api/community/admin/contributions/{cid}/moderate",
        headers=_h(tok["admin"]),
        json={"decision": "approve", "notes": "Final approval granted."},
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "ADMIN_APPROVED"


def test_allergy_passport_pdf_non_blank_and_multilingual(app_client):
    client, tok, _ = app_client

    for lang, expected_word in [("en", "Food Allergy Passport"), ("mr", "अन्न"), ("hi", "खाद्य")]:
        pdf_bytes = build_passport_pdf(
            holder_name="Demo Customer",
            lang=lang,
            mode="detailed",
            allergens=[
                {"code": "milk", "name_en": "Milk", "name_mr": "दूध", "name_hi": "दूध", "alternative_names": ["casein", "whey"]},
                {"code": "peanuts", "name_en": "Peanuts", "name_mr": "शेंगदाणे", "name_hi": "मूंगफली", "alternative_names": ["groundnut"]},
            ],
            custom_allergies=["kiwi"],
            custom_notes="Please check butter, ghee, and shared fryers.",
            emergency_contact="",
            consent_given=True,
        )
        assert len(pdf_bytes) > 1000
        reader = PdfReader(io.BytesIO(pdf_bytes))
        assert len(reader.pages) >= 1
        extracted = "\n".join(page.extract_text() or "" for page in reader.pages)
        assert "Demo Customer" in extracted
        assert "kiwi" in extracted
        assert "casein" in extracted
        assert expected_word in extracted

    # Real HTTP download endpoint returns non-blank 1-page quick PDF
    res = client.get("/api/indian/passport/pdf?mode=quick&lang=en", headers=_h(tok["cust1"]))
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    reader = PdfReader(io.BytesIO(res.content))
    assert len(reader.pages) == 1
    assert "Milk" in (reader.pages[0].extract_text() or "")
