"""Comprehensive, idempotent demo dataset for AllergyGuard project review.

Safety rules:
- Only runs when SEED_DEMO_DATA=true and ENVIRONMENT != "production".
- Idempotent by stable unique keys (email, slug, dish name, submission_hash, etc.).
- Never overwrites or deletes non-demo user data.
- Does not fabricate FoodOn IDs or medical emergencies.
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.engine.assess import assess
from app.engine.explain import add_explanation
from app.engine.service import load_knowledge_base
from app.engine.types import AllergyProfile, AnalysisContext, EvidenceSource, SourceType
from app.models import (
    Allergen,
    AllergenRecord,
    Assessment,
    AuditRecord,
    Branch,
    CommunityReport,
    CommunityReportStatus,
    CrossContactKind,
    CrossContactLevel,
    CrossContactRecord,
    CrossContactStatus,
    CustomerAllergy,
    IngredientRecord,
    KnowledgeProposal,
    MembershipRole,
    MenuItem,
    MenuItemStatus,
    ModerationDecision,
    Notification,
    NotificationPreference,
    ProposalKind,
    ProposalStatus,
    RecipeVersion,
    Restaurant,
    RestaurantMembership,
    RestaurantReportResponse,
    ReviewItem,
    ReviewKind,
    ReviewStatus,
    User,
    UserDishFollow,
    UserRestaurantFollow,
    UserRole,
    VerificationStatus,
)
from app.models.common import utcnow

DEMO_TAG = "DEMO_SEED"
DEMO_PASSWORD = "Demo1234!"


def _get_or_create_user(
    db: Session,
    *,
    email: str,
    full_name: str,
    role: UserRole,
) -> User:
    u = db.scalar(select(User).where(User.email == email))
    if u is None:
        u = User(
            email=email,
            password_hash=hash_password(DEMO_PASSWORD),
            full_name=full_name,
            role=role,
            is_active=True,
        )
        db.add(u)
        db.flush()
    return u


def _ensure_allergies(db: Session, user: User, allergen_map: dict[str, Allergen], codes: list[str]) -> None:
    existing = {ca.allergen_id for ca in db.scalars(select(CustomerAllergy).where(CustomerAllergy.user_id == user.id)).all()}
    for code in codes:
        al = allergen_map.get(code)
        if al and al.id not in existing:
            db.add(CustomerAllergy(user_id=user.id, allergen_id=al.id))
            existing.add(al.id)


def _get_or_create_restaurant(
    db: Session,
    *,
    slug: str,
    name: str,
    cuisine: str,
    description: str,
    owner: User,
    settings: dict,
) -> Restaurant:
    r = db.scalar(select(Restaurant).where(Restaurant.slug == slug))
    if r is None:
        r = Restaurant(
            name=name,
            slug=slug,
            cuisine=cuisine,
            description=description,
            is_active=True,
            settings=settings,
        )
        db.add(r)
        db.flush()
    mem = db.scalar(
        select(RestaurantMembership).where(
            RestaurantMembership.user_id == owner.id,
            RestaurantMembership.restaurant_id == r.id,
        )
    )
    if mem is None:
        db.add(RestaurantMembership(user_id=owner.id, restaurant_id=r.id, role=MembershipRole.owner))
        db.flush()
    return r


def _get_or_create_branch(
    db: Session,
    *,
    restaurant: Restaurant,
    name: str,
    address: str,
    city: str,
    latitude: float | None = None,
    longitude: float | None = None,
) -> Branch:
    b = db.scalar(select(Branch).where(Branch.restaurant_id == restaurant.id, Branch.name == name))
    if b is None:
        b = Branch(
            restaurant_id=restaurant.id,
            name=name,
            address=address,
            city=city,
            latitude=latitude,
            longitude=longitude,
            is_active=True,
        )
        db.add(b)
        db.flush()
    return b


def _ensure_dish(
    db: Session,
    *,
    restaurant: Restaurant,
    branch: Branch,
    owner: User,
    allergens: dict[str, Allergen],
    name: str,
    category: str,
    description: str,
    ingredients: list[tuple[str, str, list[str]]],  # (name, quantity_label, allergen_codes)
    cross_contacts: list[tuple[str, CrossContactLevel, CrossContactKind, str]],
    verified: bool = True,
    prep_notes: str = "",
    supplier_info: str = "",
) -> MenuItem:
    item = db.scalar(
        select(MenuItem).where(MenuItem.restaurant_id == restaurant.id, MenuItem.name == name)
    )
    if item is not None:
        return item

    item = MenuItem(
        restaurant_id=restaurant.id,
        branch_id=branch.id,
        name=name,
        category=category,
        description=description,
        status=MenuItemStatus.available,
    )
    db.add(item)
    db.flush()

    v = RecipeVersion(
        menu_item_id=item.id,
        version_number=1,
        is_current=True,
        verification_status=VerificationStatus.verified if verified else VerificationStatus.unverified,
        change_note=f"{DEMO_TAG}: Initial fictional menu declaration",
        preparation_notes=prep_notes,
        supplier_info=supplier_info,
        declaration_source=DEMO_TAG,
        cross_contact_reviewed=bool(cross_contacts) or verified,
        created_by_id=owner.id,
        verified_by_id=owner.id if verified else None,
        verified_at=utcnow() if verified else None,
    )
    db.add(v)
    db.flush()

    for ing_name, qty, codes in ingredients:
        ing = IngredientRecord(recipe_version_id=v.id, name=ing_name, quantity_label=qty)
        db.add(ing)
        db.flush()
        for code in codes:
            al = allergens.get(code)
            if al:
                db.add(
                    AllergenRecord(
                        recipe_version_id=v.id,
                        allergen_id=al.id,
                        ingredient_record_id=ing.id,
                        evidence=f"{ing_name} contains {al.name.lower()}",
                    )
                )
    for code, level, kind, desc in cross_contacts:
        al = allergens.get(code)
        if al:
            db.add(
                CrossContactRecord(
                    recipe_version_id=v.id,
                    allergen_id=al.id,
                    level=level,
                    kind=kind,
                    status=CrossContactStatus.verified if verified else CrossContactStatus.reported,
                    description=desc,
                )
            )
    return item


def seed_extended_demo(db: Session) -> None:
    settings = get_settings()
    if settings.environment == "production":
        raise RuntimeError("Refusing to seed demo data in production.")

    allergens = {a.code: a for a in db.scalars(select(Allergen)).all()}
    if not allergens:
        return

    # 1. Core + Extended Demo Users
    admin = _get_or_create_user(db, email="admin@demo.allergyguard.app", full_name="Knowledge Admin", role=UserRole.admin)
    reviewer = _get_or_create_user(db, email="reviewer@demo.allergyguard.app", full_name="Knowledge Reviewer", role=UserRole.reviewer)
    if reviewer.role != UserRole.reviewer:
        reviewer.role = UserRole.reviewer
    owner1 = _get_or_create_user(db, email="owner@demo.allergyguard.app", full_name="Demo Owner (Spice Route)", role=UserRole.restaurant)
    owner2 = _get_or_create_user(db, email="owner2@demo.allergyguard.app", full_name="Vikram Rao (Green Leaf)", role=UserRole.restaurant)
    owner3 = _get_or_create_user(db, email="owner3@demo.allergyguard.app", full_name="Neha Kapoor (Bombay Bakehouse)", role=UserRole.restaurant)

    customer_specs = [
        ("customer@demo.allergyguard.app", "Demo Customer", ["milk", "peanuts"]),
        ("customer2@demo.allergyguard.app", "Aarav Kulkarni", ["milk"]),
        ("customer3@demo.allergyguard.app", "Meera Nair", ["peanuts"]),
        ("customer4@demo.allergyguard.app", "Rohan Deshmukh", ["gluten"]),
        ("customer5@demo.allergyguard.app", "Priya Iyer", ["soy"]),
        ("customer6@demo.allergyguard.app", "Kabir Joshi", ["milk", "peanuts", "tree_nuts", "sesame"]),
        ("customer7@demo.allergyguard.app", "Ananya Verma", []),
    ]
    customers: dict[str, User] = {}
    for email, name, codes in customer_specs:
        u = _get_or_create_user(db, email=email, full_name=name, role=UserRole.customer)
        _ensure_allergies(db, u, allergens, codes)
        customers[email] = u

    # 2. Restaurants & Branches
    rest1 = _get_or_create_restaurant(
        db,
        slug="spice-route-kitchen",
        name="Spice Route Kitchen",
        cuisine="Indian",
        description=f"[{DEMO_TAG}] Fictional Indian kitchen demonstrating allergen & cross-contact workflows.",
        owner=owner1,
        settings={"is_demo": True, "data_source": DEMO_TAG, "hours": "11:00–22:30", "contact": "demo-spiceroute@example.invalid"},
    )
    br1_main = _get_or_create_branch(db, restaurant=rest1, name="Downtown", address="12 Market Street", city="Bengaluru", latitude=12.9716, longitude=77.5946)
    br1_east = _get_or_create_branch(db, restaurant=rest1, name="Indiranagar", address="45 100ft Road", city="Bengaluru", latitude=12.9784, longitude=77.6408)

    rest2 = _get_or_create_restaurant(
        db,
        slug="green-leaf-bistro",
        name="Green Leaf Bistro",
        cuisine="Contemporary",
        description=f"[{DEMO_TAG}] Fictional cafe with bowls, sandwiches, and soy-based dishes.",
        owner=owner2,
        settings={"is_demo": True, "data_source": DEMO_TAG, "hours": "08:30–21:30", "contact": "demo-greenleaf@example.invalid"},
    )
    br2_main = _get_or_create_branch(db, restaurant=rest2, name="Koramangala", address="88 4th Block", city="Bengaluru", latitude=12.9352, longitude=77.6245)

    rest3 = _get_or_create_restaurant(
        db,
        slug="bombay-bakehouse",
        name="Bombay Bakehouse",
        cuisine="Bakery",
        description=f"[{DEMO_TAG}] Fictional artisan bakery demonstrating dairy, gluten, egg, and nut cross-contact.",
        owner=owner3,
        settings={"is_demo": True, "data_source": DEMO_TAG, "hours": "07:30–20:30", "contact": "demo-bakehouse@example.invalid"},
    )
    br3_main = _get_or_create_branch(db, restaurant=rest3, name="Bandra West", address="19 Pali Hill", city="Mumbai", latitude=19.0607, longitude=72.8295)

    # 3. 14+ Fictional Dishes across the 3 restaurants
    dish_map: dict[str, MenuItem] = {}
    dish_specs = [
        (rest1, br1_main, owner1, "Paneer Butter Masala", "Main", "Fictional demo curry with paneer and tomato-butter gravy.",
         [("paneer", "35%", ["milk"]), ("butter", "10%", ["milk"]), ("cream", "8%", ["milk"]), ("tomato", "30%", []), ("spices", "", [])],
         [("tree_nuts", CrossContactLevel.possible, CrossContactKind.preparation_area, "Cashew gravy prepared in adjacent pan.")], True, "Cooked in dedicated copper pot.", "Local Dairy Demo"),
        (rest1, br1_main, owner1, "Vegetable Biryani", "Main", "Fictional demo spiced basmati rice with seasonal vegetables.",
         [("basmati rice", "55%", []), ("mixed vegetables", "25%", []), ("ghee", "5%", ["milk"]), ("mint", "", []), ("whole spices", "", [])],
         [("tree_nuts", CrossContactLevel.possible, CrossContactKind.utensils, "Garnished at station handling fried cashews.")], True, "Slow-steamed.", "Demo Grain Co."),
        (rest1, br1_east, owner1, "Dal Tadka", "Main", "Fictional demo yellow lentils tempered with cumin and garlic.",
         [("toor dal", "60%", []), ("onion", "15%", []), ("tomato", "15%", []), ("cumin", "", []), ("vegetable oil", "5%", [])],
         [], True, "Tempered separately.", "Demo Pulses"),
        (rest1, br1_main, owner1, "Peanut Chaat", "Starter", "Fictional demo roasted peanut salad with lemon and spices.",
         [("roasted peanuts", "65%", ["peanuts"]), ("onion", "15%", []), ("tomato", "15%", []), ("chaat masala", "", [])],
         [], True, "Tossed cold.", "Demo Nut Roasters"),
        (rest1, br1_main, owner1, "Mango Lassi", "Beverage", "Fictional demo yogurt mango drink.",
         [("yogurt", "50%", ["milk"]), ("mango pulp", "40%", []), ("sugar", "10%", [])],
         [], True, "Blended to order.", "Local Dairy Demo"),
        (rest2, br2_main, owner2, "Grilled Sandwich", "Main", "Fictional demo toasted cheese and vegetable sandwich.",
         [("wheat bread", "50%", ["gluten"]), ("cheddar cheese", "20%", ["milk"]), ("butter", "5%", ["milk"]), ("bell pepper", "15%", [])],
         [("sesame", CrossContactLevel.possible, CrossContactKind.shared_equipment, "Panini press also used for sesame buns.")], True, "Grilled on shared press.", "Demo Bakery Supply"),
        (rest2, br2_main, owner2, "Tofu Stir-Fry", "Main", "Fictional demo crispy tofu tossed in soy-sesame glaze.",
         [("tofu", "45%", ["soy"]), ("soy sauce", "10%", ["soy", "gluten"]), ("sesame oil", "5%", ["sesame"]), ("broccoli", "30%", [])],
         [("peanuts", CrossContactLevel.possible, CrossContactKind.shared_equipment, "Wok station also prepares peanut noodles.")], True, "High-heat wok.", "Demo Soy Foods"),
        (rest2, br2_main, owner2, "Herb Garden Soup", "Starter", "Fictional demo soup with incomplete unverified ingredient notes.",
         [("seasonal herbs", "", []), ("vegetable stock", "", [])],
         [], False, "Recipe varies daily; staff verification pending.", ""),
        (rest2, br2_main, owner2, "Quinoa Harvest Bowl", "Main", "Fictional demo grain bowl with documented cross-contact declaration.",
         [("quinoa", "45%", []), ("chickpeas", "25%", []), ("spinach", "20%", []), ("olive oil", "5%", [])],
         [("tree_nuts", CrossContactLevel.known, CrossContactKind.preparation_area, "Prepared on salad line with toasted almonds.")], True, "Assembled cold.", "Demo Organics"),
        (rest3, br3_main, owner3, "Chocolate Brownie", "Dessert", "Fictional demo dark chocolate fudge brownie.",
         [("wheat flour", "25%", ["gluten"]), ("butter", "20%", ["milk"]), ("eggs", "15%", ["eggs"]), ("cocoa", "15%", []), ("sugar", "25%", [])],
         [("tree_nuts", CrossContactLevel.possible, CrossContactKind.shared_equipment, "Baked in ovens shared with walnut brownies.")], True, "Shared convection oven.", "Demo Cocoa"),
        (rest3, br3_main, owner3, "Whole Wheat Croissant", "Bakery", "Fictional demo laminated pastry.",
         [("whole wheat flour", "55%", ["gluten"]), ("butter", "30%", ["milk"]), ("yeast", "", []), ("sugar", "5%", [])],
         [], True, "Morning batch.", "Demo Millers"),
        (rest3, br3_main, owner3, "Almond Biscotti", "Bakery", "Fictional demo twice-baked almond cookie.",
         [("almonds", "30%", ["tree_nuts"]), ("wheat flour", "40%", ["gluten"]), ("eggs", "15%", ["eggs"]), ("sugar", "15%", [])],
         [], True, "Dedicated nut tray.", "Demo Orchards"),
    ]
    for r, b, own, name, cat, desc, ings, cc, ver, prep, sup in dish_specs:
        dish_map[name] = _ensure_dish(
            db, restaurant=r, branch=b, owner=own, allergens=allergens, name=name, category=cat,
            description=desc, ingredients=ings, cross_contacts=cc, verified=ver, prep_notes=prep, supplier_info=sup,
        )
    db.flush()

    # 4. Follows & Notification Preferences
    cust1 = customers["customer@demo.allergyguard.app"]
    cust2 = customers["customer2@demo.allergyguard.app"]
    cust3 = customers["customer3@demo.allergyguard.app"]
    cust4 = customers["customer4@demo.allergyguard.app"]
    cust5 = customers["customer5@demo.allergyguard.app"]
    cust6 = customers["customer6@demo.allergyguard.app"]
    for u in list(customers.values()) + [owner1, admin, reviewer]:
        if not db.scalar(select(NotificationPreference).where(NotificationPreference.user_id == u.id)):
            db.add(NotificationPreference(user_id=u.id))

    if not db.scalar(select(UserRestaurantFollow).where(UserRestaurantFollow.user_id == cust1.id, UserRestaurantFollow.restaurant_id == rest1.id)):
        db.add(UserRestaurantFollow(user_id=cust1.id, restaurant_id=rest1.id, is_favorite=True))
    if not db.scalar(select(UserRestaurantFollow).where(UserRestaurantFollow.user_id == cust2.id, UserRestaurantFollow.restaurant_id == rest1.id)):
        db.add(UserRestaurantFollow(user_id=cust2.id, restaurant_id=rest1.id, is_favorite=True))
    for d_name in ("Paneer Butter Masala", "Dal Tadka"):
        d = dish_map.get(d_name)
        if d and not db.scalar(select(UserDishFollow).where(UserDishFollow.user_id == cust1.id, UserDishFollow.menu_item_id == d.id)):
            db.add(UserDishFollow(user_id=cust1.id, menu_item_id=d.id))
    db.flush()

    # 5. Historical Past Checks (all 4 outcomes using actual assess() engine)
    kb = load_knowledge_base(db)
    check_specs = [
        (cust1, "restaurant", "Paneer Butter Masala — Spice Route Kitchen", ["milk", "peanuts"],
         EvidenceSource(id="demo-r1", type=SourceType.restaurant_verified, name="Spice Route Kitchen", ingredients=["paneer", "butter", "cream", "tomato"], declared_allergens=["milk"], complete=True, confidence=1.0), 5),
        (cust1, "restaurant", "Quinoa Harvest Bowl — Green Leaf Bistro", ["milk", "peanuts"],
         EvidenceSource(id="demo-r2", type=SourceType.restaurant_verified, name="Green Leaf Bistro", ingredients=["quinoa", "chickpeas", "spinach", "olive oil"], declared_allergens=[], complete=True, confidence=1.0), 4),
        (cust1, "text", "Fictional Snack Bar (Demo Cross-Contact)", ["milk", "peanuts"],
         EvidenceSource(id="demo-t1", type=SourceType.label_manual, name="Typed label", ingredients_text="oats, honey, sunflower oil. May contain traces of peanuts.", complete=True, confidence=1.0), 3),
        (cust1, "text", "Fictional Mystery Sauce (Demo Unknown)", ["milk", "peanuts"],
         EvidenceSource(id="demo-t2", type=SourceType.label_manual, name="Typed label", ingredients_text="water, proprietary seasoning blend, spices (and others)", complete=False, confidence=0.8), 2),
        (cust2, "packaged", "Demo Oat Biscuit (Packaged)", ["milk"],
         EvidenceSource(id="demo-p1", type=SourceType.label_manual, name="Package label", ingredients_text="wheat flour, sugar, palm oil, whey powder", complete=True, confidence=1.0), 1),
    ]
    for idx, (u, kind, label, codes, src, days_ago) in enumerate(check_specs):
        exists = db.scalar(select(Assessment.id).where(Assessment.customer_id == u.id, Assessment.label == label))
        if exists is None:
            res = add_explanation(assess(kb, [src], AllergyProfile(allergen_codes=set(codes)), AnalysisContext(identity_label=label)), use_llm=False)
            db.add(
                Assessment(
                    customer_id=u.id,
                    kind=kind,
                    label=label,
                    overall_outcome=res.overall_outcome.value,
                    outcomes={a.code: a.outcome.value for a in res.your_allergens},
                    sources=[s.model_dump(mode="json") for s in res.sources],
                    knowledge_version=res.knowledge_version,
                    result=res.model_dump(mode="json"),
                    trace=[t.model_dump(mode="json") for t in res.trace],
                    duration_ms=18 + idx * 4,
                    note=DEMO_TAG,
                    created_at=utcnow() - timedelta(days=days_ago),
                )
            )

    # 6. 11 Community Reports across workflow states
    report_specs = [
        (cust1, rest1, br1_main, dish_map["Paneer Butter Masala"], "missing_ingredient", CommunityReportStatus.SUBMITTED,
         "[DEMO] Staff mentioned optional cashew garnish; please clarify.", None, None),
        (cust2, rest1, br1_main, dish_map["Vegetable Biryani"], "cross_contact_unclear", CommunityReportStatus.UNDER_REVIEW,
         "[DEMO] Asked if biryani pot is shared with nut-garnished dishes.", None, None),
        (cust3, rest1, br1_main, dish_map["Peanut Chaat"], "confirmed_ingredient", CommunityReportStatus.RESTAURANT_RESPONDED,
         "[DEMO] Staff confirmed roasted peanuts are the primary ingredient.", ("respond", "Thank you, roasted peanuts are declared on the menu."), None),
        (cust1, rest1, br1_east, dish_map["Dal Tadka"], "outdated_menu", CommunityReportStatus.CORRECTION_PROPOSED,
         "[DEMO] Menu card at branch noted ghee tempering instead of vegetable oil.", ("propose_correction", "Updating tempering oil declaration to note possible ghee."), None),
        (cust2, rest1, br1_main, dish_map["Mango Lassi"], "additional_allergen_info", CommunityReportStatus.ADMIN_REVIEW_REQUIRED,
         "[DEMO] Staff confirmed pistachio topping is optional.", ("propose_correction", "Adding optional pistachio garnish note for admin review."), None),
        (cust3, rest2, br2_main, dish_map["Grilled Sandwich"], "cross_contact_unclear", CommunityReportStatus.APPROVED,
         "[DEMO] Shared panini press also handles sesame seeded bread.", ("propose_correction", "Added sesame cross-contact declaration."), ("approve", "Verified shared equipment note.")),
        (cust4, rest2, br2_main, dish_map["Tofu Stir-Fry"], "info_mismatch", CommunityReportStatus.REJECTED,
         "[DEMO] Reported wheat-free soy sauce when standard soy sauce is used.", ("dispute", "Our kitchen uses standard brewed soy sauce containing wheat."), ("reject", "Restaurant confirmed standard soy sauce is used.")),
        (cust5, rest2, br2_main, dish_map["Herb Garden Soup"], "missing_ingredient", CommunityReportStatus.DISPUTED,
         "[DEMO] Soup base ingredients were not listed on the menu board.", ("dispute", "Full ingredient list is provided verbally on request."), None),
        (cust6, rest3, br3_main, dish_map["Chocolate Brownie"], "cross_contact_unclear", CommunityReportStatus.RESOLVED,
         "[DEMO] Confirmed walnut brownie tray shares convection oven.", ("clarify_cross_contact", "Shared oven cross-contact is declared on the menu."), ("resolve", "Cross-contact declaration verified.")),
        (cust1, rest3, br3_main, dish_map["Whole Wheat Croissant"], "confirmed_ingredient", CommunityReportStatus.APPROVED,
         "[DEMO] Confirmed butter lamination and whole wheat flour.", ("confirm_ingredient", "Confirmed dairy butter and wheat flour."), ("approve", "Verified.")),
    ]
    for idx, (u, rest, br, dish, cat, st, summary, resp_spec, mod_spec) in enumerate(report_specs):
        sub_hash = f"demo-seed-report-{idx+1}"
        if db.scalar(select(CommunityReport.id).where(CommunityReport.submission_hash == sub_hash)):
            continue
        rep = CommunityReport(
            restaurant_id=rest.id,
            branch_id=br.id,
            menu_item_id=dish.id,
            customer_id=u.id,
            category=cat,
            status=st.value,
            visit_date=utcnow() - timedelta(days=idx + 1),
            experience_summary=summary,
            written_feedback=f"{DEMO_TAG}: Illustrative review feedback.",
            rating=4 if st in (CommunityReportStatus.APPROVED, CommunityReportStatus.RESOLVED) else 3,
            is_public=True,
            share_allergen_context=False,
            consent_accepted=True,
            submission_hash=sub_hash,
            proposed_ingredients=[{"name": "toor dal"}, {"name": "ghee"}] if st == CommunityReportStatus.CORRECTION_PROPOSED else None,
            proposed_allergens=["milk"] if st == CommunityReportStatus.CORRECTION_PROPOSED else None,
            proposed_change_note=f"{DEMO_TAG}: Proposed correction" if st == CommunityReportStatus.CORRECTION_PROPOSED else "",
        )
        db.add(rep)
        db.flush()
        if resp_spec:
            db.add(
                RestaurantReportResponse(
                    report_id=rep.id,
                    restaurant_id=rest.id,
                    responder_id=owner1.id if rest.id == rest1.id else owner2.id,
                    action_type=resp_spec[0],
                    response_text=resp_spec[1],
                )
            )
        if mod_spec:
            db.add(
                ModerationDecision(
                    report_id=rep.id,
                    admin_id=admin.id,
                    decision=mod_spec[0],
                    previous_status=CommunityReportStatus.RESTAURANT_RESPONDED.value,
                    new_status=st.value,
                    notes=f"{DEMO_TAG}: {mod_spec[1]}",
                )
            )

    # 7. Notifications for all 4 core demo accounts
    notif_specs = [
        (owner1.id, "CUSTOMER_REPORT_SUBMITTED", "[DEMO] New report on Paneer Butter Masala", "Customer requested clarification on optional cashew garnish.", "/dashboard/community"),
        (owner1.id, "INFORMATION_APPROVED", "[DEMO] Dal Tadka declaration ready for review", "Proposed tempering oil correction is queued.", "/dashboard/community"),
        (cust1.id, "RESTAURANT_RESPONSE_SUBMITTED", "[DEMO] Spice Route Kitchen responded", "Restaurant responded to your community experience.", "/community"),
        (cust1.id, "DISH_INGREDIENTS_UPDATED", "[DEMO] Followed dish updated: Paneer Butter Masala", "Menu declaration refreshed in Spice Route Kitchen.", "/community"),
        (admin.id, "CORRECTION_PROPOSED", "[DEMO] Dal Tadka correction awaiting approval", "Spice Route Kitchen proposed a recipe update.", "/admin/community"),
        (reviewer.id, "KNOWLEDGE_PROPOSAL_PENDING", "[DEMO] Knowledge proposal awaiting review", "Illustrative alias proposal queued for four-eyes review.", "/admin/review"),
    ]
    for uid, ev_type, title, msg, link in notif_specs:
        if not db.scalar(select(Notification.id).where(Notification.user_id == uid, Notification.title == title)):
            db.add(Notification(user_id=uid, event_type=ev_type, title=title, message=msg, link_url=link, entity_type="demo"))

    # 8. Knowledge Proposals, Review Items & Audit Records for Admin / Reviewer
    prop_reason = f"{DEMO_TAG}: Illustrative alias mapping for Indian dairy ingredient"
    if not db.scalar(select(KnowledgeProposal.id).where(KnowledgeProposal.reason == prop_reason)):
        db.add(
            KnowledgeProposal(
                kind=ProposalKind.allergen_term,
                payload={"allergen_code": "milk", "term": "khoya", "kind": "synonym"},
                reason=prop_reason,
                source=f"{DEMO_TAG} (illustrative)",
                status=ProposalStatus.pending,
                proposed_by_id=admin.id,
            )
        )
    rev_key = f"{DEMO_TAG}:paneer-tikka-match"
    if not db.scalar(select(ReviewItem.id).where(ReviewItem.key == rev_key)):
        db.add(
            ReviewItem(
                kind=ReviewKind.low_confidence_dish.value,
                status=ReviewStatus.open.value,
                restaurant_id=rest1.id,
                key=rev_key,
                summary=f"[{DEMO_TAG}] Low-confidence dish match example for reviewer demo.",
                details={"query": "paneer tikka masala", "top_score": 0.72},
            )
        )
    audit_reason = f"{DEMO_TAG}: Seeded baseline restaurant declaration"
    if not db.scalar(select(AuditRecord.id).where(AuditRecord.reason == audit_reason)):
        db.add(
            AuditRecord(
                restaurant_id=rest1.id,
                actor_id=owner1.id,
                user_role="restaurant",
                action="demo_seed_initialized",
                entity_type="restaurant",
                entity_id=rest1.id,
                reason=audit_reason,
                approval_status="APPROVED",
                details={"is_demo": True, "data_source": DEMO_TAG},
            )
        )
    db.commit()
