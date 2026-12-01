"""Location: telling same-named restaurants apart by distance, and keeping the customer's position private."""

import logging

import pytest

from app.core.geo import bounding_box, haversine_km
from tests.helpers import add_item, auth, login, new_customer, new_restaurant

BLR = (12.9716, 77.5946)  # central Bengaluru
MYS = (12.2958, 76.6394)  # Mysuru, about 126 km away


def _set_location(client, h, rid, bid, lat, lon):
    r = client.patch(f"/api/restaurants/{rid}/branches/{bid}", headers=h, json={"latitude": lat, "longitude": lon})
    assert r.status_code == 200, r.text
    return r.json()


def _search(client, cust, lat, lon, **kw):
    r = client.post("/api/public/restaurants/search", headers=cust, json={"latitude": lat, "longitude": lon, **kw})
    assert r.status_code == 200, r.text
    return r.json()


def test_distance_math():
    assert haversine_km(*BLR, *BLR) == pytest.approx(0, abs=1e-9)
    assert haversine_km(*BLR, *MYS) == pytest.approx(126, rel=0.03)
    assert haversine_km(0, 0, 0, 180) == pytest.approx(20015, rel=0.001)  # half the Earth
    # The prefilter box always contains the circle, including near the poles and the date line.
    for lat, lon, r in [(12.97, 77.59, 25), (89.9, 10, 50), (0, 179.9, 30), (-45, -179.95, 100)]:
        a, b, c, d = bounding_box(lat, lon, r)
        assert a <= lat <= b and a < b and c <= d


def test_same_name_restaurants_are_told_apart_by_distance(client):
    near_h, near_id, near_b = new_restaurant(client, name="Twin Kitchen")
    far_h, far_id, far_b = new_restaurant(client, name="Twin Kitchen")
    _set_location(client, near_h, near_id, near_b, BLR[0] + 0.004, BLR[1])  # ~0.4 km from the customer
    _set_location(client, far_h, far_id, far_b, *MYS)
    cust = new_customer(client)
    found = _search(client, cust, *BLR, q="twin", radius_km=200)
    assert [r["id"] for r in found] == [near_id, far_id]  # nearest first
    assert found[0]["nearest_km"] < 1 < 100 < found[1]["nearest_km"]
    assert found[0]["branches"][0]["distance_km"] == found[0]["nearest_km"]
    # A small radius leaves only the near one.
    assert [r["id"] for r in _search(client, cust, *BLR, q="twin", radius_km=5)] == [near_id]


def test_branches_of_one_restaurant_are_ordered_by_distance(client):
    h, rid, bid = new_restaurant(client, name="Chain Kitchen")
    _set_location(client, h, rid, bid, *MYS)
    r = client.post(f"/api/restaurants/{rid}/branches", headers=h,
                    json={"name": "Indiranagar", "city": "Bengaluru", "latitude": BLR[0] + 0.01, "longitude": BLR[1]})
    assert r.status_code == 201
    cust = new_customer(client)
    (found,) = _search(client, cust, *BLR, q="chain kitchen", radius_km=200)
    assert [b["name"] for b in found["branches"]] == ["Indiranagar", "Central"]


def test_branches_without_a_location_are_not_returned_by_distance_search(client):
    h, rid, bid = new_restaurant(client, name="Nowhere Kitchen")
    cust = new_customer(client)
    assert _search(client, cust, *BLR, q="nowhere kitchen", radius_km=200) == []
    # The name search still finds it, with no distance shown.
    r = client.get("/api/public/restaurants?q=nowhere", headers=cust).json()
    assert r and r[0]["branches"][0]["distance_km"] is None


def test_inactive_restaurants_and_branches_are_not_found(client):
    h, rid, bid = new_restaurant(client, name="Closed Kitchen")
    _set_location(client, h, rid, bid, *BLR)
    cust = new_customer(client)
    assert _search(client, cust, *BLR, q="closed kitchen")
    assert client.patch(f"/api/restaurants/{rid}/branches/{bid}", headers=h, json={"is_active": False}).status_code == 200
    assert _search(client, cust, *BLR, q="closed kitchen") == []


@pytest.mark.parametrize("body", [
    {"latitude": 91, "longitude": 0}, {"latitude": 0, "longitude": 181}, {"latitude": "x", "longitude": 0},
    {"latitude": 0}, {"longitude": 0}, {"latitude": 0, "longitude": 0, "radius_km": 0},
    {"latitude": 0, "longitude": 0, "radius_km": 5000}, {"latitude": 0, "longitude": 0, "q": "x" * 101},
])
def test_search_rejects_bad_positions(client, body):
    cust = new_customer(client)
    assert client.post("/api/public/restaurants/search", headers=cust, json=body).status_code == 422


@pytest.mark.parametrize("body", [{"latitude": 12.9}, {"longitude": 77.5}, {"latitude": 95, "longitude": 0},
                                  {"latitude": 0, "longitude": 200}])
def test_branch_location_is_validated(client, body):
    h, rid, bid = new_restaurant(client)
    assert client.patch(f"/api/restaurants/{rid}/branches/{bid}", headers=h, json=body).status_code == 422
    assert client.post(f"/api/restaurants/{rid}/branches", headers=h, json={"name": "X", **body}).status_code == 422


def test_location_can_be_cleared(client):
    h, rid, bid = new_restaurant(client)
    _set_location(client, h, rid, bid, *BLR)
    r = client.patch(f"/api/restaurants/{rid}/branches/{bid}", headers=h, json={"latitude": None, "longitude": None})
    assert r.status_code == 200 and r.json()["latitude"] is None and r.json()["longitude"] is None


def test_only_owners_set_branch_locations(client):
    from tests.test_security import _member
    h, rid, bid = new_restaurant(client)
    manager = _member(client, h, rid, "manager")
    r = client.patch(f"/api/restaurants/{rid}/branches/{bid}", headers=manager, json={"latitude": 1, "longitude": 1})
    assert r.status_code == 403


def test_search_needs_a_signed_in_customer_or_user(client):
    assert client.post("/api/public/restaurants/search", json={"latitude": 0, "longitude": 0}).status_code == 401


def test_public_results_expose_distance_but_not_the_branch_coordinates(client):
    h, rid, bid = new_restaurant(client, name="Private Coords Kitchen")
    _set_location(client, h, rid, bid, *BLR)
    cust = new_customer(client)
    text = client.post("/api/public/restaurants/search", headers=cust,
                       json={"latitude": BLR[0], "longitude": BLR[1], "q": "private coords"}).text
    assert "distance_km" in text and "latitude" not in text and "longitude" not in text


def test_customers_position_is_not_stored_or_logged(client, caplog):
    """The position the customer sends must not appear in logs, stored checks, or the data export."""
    caplog.set_level(logging.DEBUG)
    h, rid, bid = new_restaurant(client, name="Privacy Kitchen")
    _set_location(client, h, rid, bid, *BLR)
    item = add_item(client, h, rid, bid, name="Privacy Dish")
    cust = new_customer(client)
    lat, lon = 12.971599, 77.594601  # distinctive values to look for
    found = _search(client, cust, lat, lon, q="privacy kitchen")
    r = client.post("/api/analyze/restaurant", headers=cust, data={
        "restaurant_id": str(rid), "branch_id": str(bid), "menu_item_id": str(item["id"]), "dish_name": ""})
    assert r.status_code == 200 and found
    export = client.get("/api/me/export", headers=cust).text
    history = client.get("/api/me/assessments", headers=cust).text
    logs = "\n".join(x.getMessage() for x in caplog.records)
    for needle in ("12.971599", "77.594601", "12.9716", "77.5946"):
        assert needle not in logs, f"{needle} in logs"
        assert needle not in export and needle not in history, f"{needle} stored"


def test_the_demo_restaurant_has_a_location(client):
    cust = login(client, "customer@demo.allergyguard.app")
    found = _search(client, cust, *BLR, q="spice route")
    assert found and found[0]["nearest_km"] < 1
