"""Phase 3 integration & evaluation tests:
- Restaurant safety invariants (dish photo never proves absence, custom allergens, versioning, shared equipment)
- Real-world OCR manifest validation & duplicate/provenance checks
- Expert review sheet integrity check
"""

from __future__ import annotations

import io
import json
from pathlib import Path

from PIL import Image, ImageDraw

from app.evaluation.expert_review import summarize_review
from app.evaluation.ocr_eval import validate_manifest
from app.restaurant import pipeline as rp
from app.restaurant.vision import DishGuess
from app.seed.seed import DEMO_CUSTOMER_EMAIL, DEMO_OWNER_EMAIL
from tests.helpers import add_item, login, new_customer, new_restaurant


def _dish_photo() -> bytes:
    img = Image.new("RGB", (640, 480), (190, 140, 80))
    ImageDraw.Draw(img).ellipse((120, 100, 500, 380), fill=(220, 190, 130))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def _analyze_rest(client, headers, images=(), **form):
    files = [("images", (f"d{i}.jpg", data, "image/jpeg")) for i, data in enumerate(images)]
    return client.post("/api/analyze/restaurant", headers=headers, data=form, files=files or None)


def test_dish_photo_never_proves_absence_even_for_allergen_free_dish(client, monkeypatch):
    owner = login(client, DEMO_OWNER_EMAIL)
    rid = client.get("/api/auth/me", headers=owner).json()["memberships"][0]["restaurant_id"]
    bid = client.get(f"/api/restaurants/{rid}", headers=owner).json()["branches"][0]["id"]
    cust = login(client, DEMO_CUSTOMER_EMAIL)

    # Photo guesses Chana Masala (which has no milk/peanuts), but photo-only must remain UNKNOWN
    monkeypatch.setattr(
        rp,
        "identify_dish",
        lambda imgs, names: DishGuess(
            is_food=True, dish_description="chickpea curry", menu_choice="Chana Masala", confidence=0.95
        ),
    )
    body = _analyze_rest(client, cust, [_dish_photo()], restaurant_id=rid, branch_id=bid).json()
    outcomes = {a["code"]: a["outcome"] for a in body["result"]["your_allergens"]}
    assert outcomes == {"milk": "UNKNOWN", "peanuts": "UNKNOWN"}


def test_restaurant_custom_allergen_shared_equipment_and_versioning(client):
    h, rid, bid = new_restaurant(client)
    item = add_item(
        client,
        h,
        rid,
        bid,
        name="Pav Bhaji",
        ingredients=[{"name": "potato"}, {"name": "amul butter"}, {"name": "pav bhaji masala"}],
        cross=[{"allergen_code": "peanuts", "level": "possible", "kind": "shared_equipment", "description": "Shared tawa/griddle"}],
        verified=True,
    )
    assert item["id"] > 0

    cust = new_customer(client, codes=("milk", "peanuts"), custom=("potato",))
    body = _analyze_rest(client, cust, restaurant_id=rid, branch_id=bid, menu_item_id=item["id"]).json()
    assert body["dish"]["recipe_version"] == 1
    outcomes = {a["code"]: a["outcome"] for a in body["result"]["your_allergens"]}
    assert outcomes["milk"] == "PRESENT"
    assert outcomes["peanuts"] == "POSSIBLE_CROSS_CONTACT"
    assert outcomes["custom:potato"] == "PRESENT"


def test_ocr_manifest_validation_rejects_duplicates_and_tracks_provenance(tmp_path: Path):
    img1 = tmp_path / "p1.png"
    img2 = tmp_path / "p2_dup.png"
    im = Image.new("RGB", (120, 60), "white")
    im.save(img1, "PNG")
    img2.write_bytes(img1.read_bytes())

    manifest = {
        "description": "Test provenance",
        "cases": [
            {
                "image": "p1.png",
                "reference": "Wheat flour, milk.",
                "allergens": ["wheat", "gluten", "milk"],
                "conditions": ["clean"],
                "is_real_photo": False,
                "verified_by_human": False,
            },
            {
                "image": "p2_dup.png",
                "reference": "Wheat flour, milk.",
                "allergens": ["wheat", "gluten", "milk"],
                "conditions": ["clean"],
                "is_real_photo": True,
                "verified_by_human": False,
            },
        ],
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    report = validate_manifest(tmp_path)
    assert report["total_cases"] == 2
    assert report["real_photos"] == 1
    assert report["synthetic_or_fixture"] == 1
    assert report["meets_50_real_target"] is False
    assert len(report["exact_duplicates"]) == 1
    assert report["valid"] is False


def test_expert_review_sheet_preserves_unreviewed_state():
    sheet = Path(__file__).resolve().parents[2] / "docs" / "expert-review-sheet.csv"
    summary = summarize_review(sheet)
    assert summary["total"] == 255
    assert summary["reviewed"] == 0
    assert summary["pending"] == 255
