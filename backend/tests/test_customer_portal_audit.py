"""Regression tests for Customer Portal Audit Work Packages A-L."""

from __future__ import annotations

import uuid


def _register_customer_headers(client) -> dict[str, str]:
    email = f"portal-{uuid.uuid4().hex[:8]}@example.com"
    res = client.post(
        "/api/auth/register/customer",
        json={
            "email": email,
            "password": "Password123!",
            "full_name": "Portal Tester",
            "allergy_profile": {"allergen_codes": ["peanuts", "tree_nuts"], "custom_allergies": []},
        },
    )
    assert res.status_code == 201, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_text_analysis_uses_fast_deterministic_explanation_by_default(client):
    """Text checks must not block on OpenRouter LLM when use_llm_explanations_by_default is False."""
    headers = _register_customer_headers(client)
    res = client.post(
        "/api/analyze/text",
        headers=headers,
        json={
            "product_name": "Tadka Crunch Spicy Masala Mixture",
            "ingredients_text": "Gram flour, peanuts, rice flakes, edible vegetable oil, red chilli powder, salt.",
            "may_contain_text": "May contain tree nuts.",
        },
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["explanation_source"] == "template"
    assert body["overall_outcome"] in {"PRESENT", "POSSIBLE_CROSS_CONTACT", "UNKNOWN", "NOT_LISTED_IN_VERIFIED_RECORDS"}


def test_unregistered_restaurant_check_any_dish_optional_name_and_known_ingredients(client):
    """RF-20/RF-21/RF-22: Dish name works without restaurant_name and evaluates known_ingredients/staff_notes."""
    headers = _register_customer_headers(client)
    res = client.post(
        "/api/analyze/restaurant",
        headers=headers,
        data={
            "dish_name": "Paneer Butter Masala",
            "known_ingredients": "Paneer, tomato puree, cashew paste garnish, butter, cream",
            "staff_notes": "Prepared in kitchen that also uses almonds.",
        },
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["restaurant"]["registered"] is False
    assert body["restaurant"]["name"] == "Unregistered restaurant"
    assert body["result"]["explanation_source"] == "template"
    outcomes = {a["code"]: a["outcome"] for a in body["result"]["your_allergens"]}
    assert outcomes["tree_nuts"] == "PRESENT"


def test_history_marks_assessment_outdated_when_allergy_profile_changes(client):
    """SI/HC/MA: Changing saved allergy profile invalidates freshness of prior assessments."""
    headers = _register_customer_headers(client)
    client.put(
        "/api/me/allergy-profile",
        headers=headers,
        json={"allergen_codes": ["peanuts"], "custom_allergies": []},
    )
    check = client.post(
        "/api/analyze/text",
        headers=headers,
        json={
            "product_name": "Almond Biscotti",
            "ingredients_text": "Wheat flour, almonds, sugar, butter.",
            "may_contain_text": "",
        },
    )
    assert check.status_code == 200
    aid = check.json()["assessment_id"]

    before = client.get(f"/api/me/assessments/{aid}", headers=headers)
    assert before.status_code == 200
    assert before.json()["outdated"] is False

    upd = client.put(
        "/api/me/allergy-profile",
        headers=headers,
        json={"allergen_codes": ["peanuts", "tree_nuts"], "custom_allergies": []},
    )
    assert upd.status_code == 200

    after = client.get(f"/api/me/assessments/{aid}", headers=headers)
    assert after.status_code == 200
    assert after.json()["outdated"] is True
    assert any("allergy profile has changed" in r.lower() for r in after.json()["outdated_reasons"])
