"""Integration tests for AllergyGuard 3.0 features (Indian dictionary, dishes, detector,
restaurant questions, comparisons, learning, allergy passport, history insights, corrections, awareness)."""

from app.seed.seed import DEMO_ADMIN_EMAILS
from tests.helpers import login, new_customer


def test_indian_dictionary_and_dishes(client):
    h = new_customer(client)
    r = client.get("/api/indian/ingredients?q=हिंग", headers=h)
    assert r.status_code == 200
    assert any(x["slug"] == "hing" for x in r.json())

    d = client.get("/api/indian/dishes/misal-pav", headers=h)
    assert d.status_code == 200
    assert "disclaimer" in d.json()
    assert "base" in d.json()["ingredients_breakdown"]


def test_hidden_detector_and_questions(client):
    h = new_customer(client)
    hd = client.post("/api/indian/hidden-detector", json={"text": "sodium caseinate, besan, hing"}, headers=h)
    assert hd.status_code == 200
    assert any(m["slug"] == "besan" for m in hd.json()["indian_matches"])

    qa = client.post("/api/indian/restaurant-questions", json={"language": "mr", "dish_slug": "butter-chicken"}, headers=h)
    assert qa.status_code == 200
    assert qa.json()["language"] == "mr"
    assert len(qa.json()["ingredient_questions"]) >= 1


def test_comparison_learning_passport_and_corrections(client):
    ch = new_customer(client)
    ah = login(client, DEMO_ADMIN_EMAILS[0])

    cmp_res = client.post("/api/indian/comparisons", json={
        "products": [
            {"label": "A", "ingredients_text": "wheat flour, milk solids"},
            {"label": "B", "ingredients_text": "rice flour, salt"},
        ]
    }, headers=ch)
    assert cmp_res.status_code == 200
    assert len(cmp_res.json()["products"]) == 2

    lp = client.post("/api/indian/learning/progress", json={"module_slug": "ingredient-lists", "answers": {"q1": 1}}, headers=ch)
    assert lp.status_code == 200
    assert lp.json()["completed"] is True

    # Passport consent + share + revoke
    client.put("/api/indian/passport", json={"preferred_language": "hi", "consent_given": True}, headers=ch)
    tok = client.post("/api/indian/passport/share", json={"label": "Test"}, headers=ch).json()
    pub = client.get(f"/api/public/passport/{tok['token']}")
    assert pub.status_code == 200
    client.delete(f"/api/indian/passport/share/{tok['id']}", headers=ch)
    assert client.get(f"/api/public/passport/{tok['token']}").status_code == 404

    # Community correction + admin approval
    cor = client.post("/api/indian/corrections", json={
        "target_type": "ingredient",
        "target_slug": "besan",
        "correction_kind": "missing_alias",
        "proposed_value": {"value": "kadale hittu"},
        "note": "Kannada name for besan",
    }, headers=ch)
    assert cor.status_code == 201
    cid = cor.json()["id"]
    dec = client.post(f"/api/admin/indian/corrections/{cid}/decision", json={"status": "approved"}, headers=ah)
    assert dec.status_code == 200
    assert dec.json()["status"] == "approved"
