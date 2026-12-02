"""End-to-end tests for AllergyGuard Community Intelligence (Scenarios A-F)
using FastAPI TestClient, real SQLAlchemy persistence, and live WebSocket connections.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.routes.community import router as community_router
from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.session import get_db
from app.models import (
    Allergen,
    Branch,
    MembershipRole,
    MenuItem,
    MenuItemStatus,
    RecipeVersion,
    Restaurant,
    RestaurantMembership,
    User,
    UserRole,
    VerificationStatus,
)


@pytest.fixture()
def env():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    # Point WS auth SessionLocal at our test DB too
    import app.api.routes.community as community_route

    orig_session_local = community_route.SessionLocal
    community_route.SessionLocal = TestingSession

    test_app = FastAPI()
    test_app.include_router(community_router, prefix="/api")

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    test_app.dependency_overrides[get_db] = override_get_db

    with TestingSession() as db:
        milk = Allergen(code="milk", name="Milk")
        nuts = Allergen(code="tree_nuts", name="Tree nuts")
        db.add_all([milk, nuts])

        admin = User(email="admin@test.local", password_hash=hash_password("pw"), full_name="Admin", role=UserRole.admin)
        rest_owner = User(email="owner@test.local", password_hash=hash_password("pw"), full_name="Owner X", role=UserRole.restaurant)
        other_owner = User(email="other@test.local", password_hash=hash_password("pw"), full_name="Owner Y", role=UserRole.restaurant)
        cust_a = User(email="custa@test.local", password_hash=hash_password("pw"), full_name="Customer A", role=UserRole.customer)
        cust_b = User(email="custb@test.local", password_hash=hash_password("pw"), full_name="Customer B", role=UserRole.customer)
        db.add_all([admin, rest_owner, other_owner, cust_a, cust_b])
        db.flush()

        rest_x = Restaurant(name="Spice Villa", slug="spice-villa", cuisine="Indian")
        rest_y = Restaurant(name="Other Bistro", slug="other-bistro", cuisine="Cafe")
        db.add_all([rest_x, rest_y])
        db.flush()

        db.add(RestaurantMembership(user_id=rest_owner.id, restaurant_id=rest_x.id, role=MembershipRole.owner))
        db.add(RestaurantMembership(user_id=other_owner.id, restaurant_id=rest_y.id, role=MembershipRole.owner))

        br_x = Branch(restaurant_id=rest_x.id, name="Main", city="Pune")
        br_y = Branch(restaurant_id=rest_y.id, name="Main", city="Pune")
        db.add_all([br_x, br_y])
        db.flush()

        dish = MenuItem(
            restaurant_id=rest_x.id,
            branch_id=br_x.id,
            name="Paneer Butter Masala",
            description="Rich tomato gravy with paneer",
            category="Main",
            status=MenuItemStatus.available,
        )
        dish_y = MenuItem(
            restaurant_id=rest_y.id,
            branch_id=br_y.id,
            name="Green Salad",
            category="Salad",
            status=MenuItemStatus.available,
        )
        db.add_all([dish, dish_y])
        db.flush()

        rv = RecipeVersion(
            menu_item_id=dish.id,
            version_number=1,
            is_current=True,
            verification_status=VerificationStatus.unverified,
            change_note="Initial menu entry",
            created_by_id=rest_owner.id,
        )
        db.add(rv)
        db.commit()

        tokens = {
            "admin": create_access_token(admin.id, "admin"),
            "owner": create_access_token(rest_owner.id, "restaurant"),
            "other_owner": create_access_token(other_owner.id, "restaurant"),
            "cust_a": create_access_token(cust_a.id, "customer"),
            "cust_b": create_access_token(cust_b.id, "customer"),
        }
        ids = {"rest_x": rest_x.id, "rest_y": rest_y.id, "dish": dish.id, "dish_y": dish_y.id}

    with TestClient(test_app) as client:
        yield client, tokens, ids

    test_app.dependency_overrides.clear()
    community_route.SessionLocal = orig_session_local


def _hdr(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_scenarios_a_through_e_full_cross_role_and_websocket_flow(env):
    client, tokens, ids = env
    rest_x, dish = ids["rest_x"], ids["dish"]

    # Customer B follows the dish so they receive menu/approval notifications
    r_fol = client.post(f"/api/community/follows/dishes/{dish}", headers=_hdr(tokens["cust_b"]))
    assert r_fol.status_code == 200

    # Connect Customer B and Restaurant Owner via live WebSockets
    with (
        client.websocket_connect(f"/api/ws?token={tokens['cust_b']}") as ws_cust_b,
        client.websocket_connect(f"/api/ws?token={tokens['owner']}") as ws_owner,
    ):
        ws_cust_b.send_json({"action": "subscribe", "room": f"public:dish:{dish}"})
        sub_ack = ws_cust_b.receive_json()
        assert sub_ack["type"] == "subscribed"

        # --- SCENARIO A: Admin updates shared dish declaration ---
        res_a = client.put(
            f"/api/community/admin/restaurants/{rest_x}/menu/{dish}/declaration",
            headers=_hdr(tokens["admin"]),
            json={
                "ingredients": [{"name": "paneer", "quantity_label": "40%"}, {"name": "butter"}],
                "allergen_codes": ["milk"],
                "cross_contacts": [],
                "change_note": "Admin verified base dairy ingredients",
                "expected_version": 1,
            },
        )
        assert res_a.status_code == 200
        assert res_a.json()["version_number"] == 2
        assert res_a.json()["verification_status"] == "verified"

        ev_b = ws_cust_b.receive_json()
        assert ev_b["event_type"] == "DISH_INGREDIENTS_UPDATED"
        ev_owner = ws_owner.receive_json()
        assert ev_owner["event_type"] == "DISH_INGREDIENTS_UPDATED"

        # --- SCENARIO B: Customer A submits an experience report ---
        res_b = client.post(
            "/api/community/reports",
            headers=_hdr(tokens["cust_a"]),
            json={
                "restaurant_id": rest_x,
                "menu_item_id": dish,
                "category": "missing_ingredient",
                "order_details": "Private order #991",
                "relevant_allergens": ["tree_nuts"],
                "disclosed_ingredients": "cashew gravy",
                "experience_summary": "Staff confirmed gravy is thickened with cashew paste.",
                "is_public": True,
                "share_allergen_context": False,
                "consent_accepted": True,
            },
        )
        assert res_b.status_code == 201
        report_id = res_b.json()["id"]
        assert res_b.json()["status"] == "SUBMITTED"

        ev_owner_rep = ws_owner.receive_json()
        assert ev_owner_rep["event_type"] == "CUSTOMER_REPORT_SUBMITTED"
        assert "order_details" not in str(ev_owner_rep)

        # --- SCENARIO C: Restaurant reviews & proposes correction ---
        res_c = client.post(
            f"/api/community/restaurant/reports/{report_id}/respond",
            headers=_hdr(tokens["owner"]),
            json={
                "action_type": "propose_correction",
                "response_text": "Confirmed, we use cashew paste in the gravy.",
                "proposed_ingredients": [
                    {"name": "paneer", "quantity_label": "40%"},
                    {"name": "butter"},
                    {"name": "cashew paste"},
                ],
                "proposed_allergens": ["milk", "tree_nuts"],
                "proposed_change_note": "Added cashew paste & tree_nuts declaration",
            },
        )
        assert res_c.status_code == 200
        assert res_c.json()["status"] == "CORRECTION_PROPOSED"
        # Original customer submission preserved
        assert "cashew paste" in res_c.json()["experience_summary"]

        ev_b_prop = ws_cust_b.receive_json()
        assert ev_b_prop["event_type"] == "CORRECTION_PROPOSED"

        # --- SCENARIO D: Admin approves the proposed correction ---
        res_d = client.post(
            f"/api/community/admin/reports/{report_id}/moderate",
            headers=_hdr(tokens["admin"]),
            json={"decision": "approve", "notes": "Verified cashew paste declaration"},
        )
        assert res_d.status_code == 200
        assert res_d.json()["status"] == "APPROVED"

        ev_b_app = ws_cust_b.receive_json()
        assert ev_b_app["event_type"] == "INFORMATION_APPROVED"

    # --- SCENARIO E: Customer B views updated dish insights + privacy check ---
    insights = client.get(
        f"/api/community/restaurants/{rest_x}/dishes/{dish}/insights",
        headers=_hdr(tokens["cust_b"]),
    )
    assert insights.status_code == 200
    body = insights.json()
    assert body["dish"]["version_number"] == 3
    assert "tree_nuts" in body["dish"]["declared_allergens"]
    assert body["community_summary"]["total_reports"] == 1
    # Private order_details & relevant_allergens (share_allergen_context=False) must NOT leak
    exp = body["experiences"][0]
    assert exp["order_details"] == ""
    assert exp["relevant_allergens"] == []
    assert len(exp["responses"]) == 1

    # Customer B received unread notifications
    notif_count = client.get("/api/community/notifications/unread-count", headers=_hdr(tokens["cust_b"]))
    assert notif_count.status_code == 200
    assert notif_count.json()["unread_count"] >= 2

    # Restaurant analytics reflects real persisted report
    analytics = client.get("/api/community/restaurant/analytics", headers=_hdr(tokens["owner"]))
    assert analytics.status_code == 200
    assert analytics.json()["total_reports"] == 1
    assert analytics.json()["resolved_reports"] == 1

    # Admin audit log recorded every action
    audit = client.get("/api/community/admin/audit", headers=_hdr(tokens["admin"]))
    assert audit.status_code == 200
    assert audit.json()["total"] >= 4


def test_scenario_f_security_concurrency_duplicates_and_preferences(env):
    client, tokens, ids = env
    rest_x, dish, dish_y = ids["rest_x"], ids["dish"], ids["dish_y"]

    # 1. Customer cannot access admin APIs
    assert client.get("/api/community/admin/reports", headers=_hdr(tokens["cust_a"])).status_code == 403

    # 2. Restaurant Y cannot modify Restaurant X's dish
    assert (
        client.put(
            f"/api/community/restaurant/menu/{dish}/declaration",
            headers=_hdr(tokens["other_owner"]),
            json={"ingredients": [{"name": "salt"}], "allergen_codes": [], "change_note": "hijack"},
        ).status_code
        == 404
    )

    # 3. Duplicate submission within 24h rejected (409)
    payload = {
        "restaurant_id": rest_x,
        "menu_item_id": dish,
        "category": "outdated_menu",
        "experience_summary": "Menu lists old seasonal garnish",
        "consent_accepted": True,
    }
    assert client.post("/api/community/reports", headers=_hdr(tokens["cust_a"]), json=payload).status_code == 201
    assert client.post("/api/community/reports", headers=_hdr(tokens["cust_a"]), json=payload).status_code == 409

    # 4. Concurrent update with stale expected_version rejected (409)
    assert (
        client.put(
            f"/api/community/restaurant/menu/{dish}/declaration",
            headers=_hdr(tokens["owner"]),
            json={"ingredients": [{"name": "paneer"}], "allergen_codes": ["milk"], "change_note": "stale", "expected_version": 99},
        ).status_code
        == 409
    )

    # 5. Unauthorized WebSocket room subscription rejected
    with client.websocket_connect(f"/api/ws?token={tokens['cust_a']}") as ws:
        ws.send_json({"action": "subscribe", "room": f"restaurant:{rest_x}"})
        assert ws.receive_json()["type"] == "forbidden"
        ws.send_json({"action": "subscribe", "room": "role:admin"})
        assert ws.receive_json()["type"] == "forbidden"

    # 6. Notification preferences respected
    client.put(
        "/api/community/notifications/preferences",
        headers=_hdr(tokens["cust_b"]),
        json={"in_app_enabled": False, "menu_updates_enabled": False, "report_updates_enabled": False, "moderation_alerts_enabled": False, "followed_only": True},
    )
    before = client.get("/api/community/notifications/unread-count", headers=_hdr(tokens["cust_b"])).json()["unread_count"]
    client.post(f"/api/community/follows/dishes/{dish}", headers=_hdr(tokens["cust_b"]))
    client.put(
        f"/api/community/admin/restaurants/{rest_x}/menu/{dish}/declaration",
        headers=_hdr(tokens["admin"]),
        json={"ingredients": [{"name": "paneer"}], "allergen_codes": ["milk"], "change_note": "silent update"},
    )
    after = client.get("/api/community/notifications/unread-count", headers=_hdr(tokens["cust_b"])).json()["unread_count"]
    assert after == before
