"""AllergyGuard Community Intelligence APIs & WebSocket endpoint."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated, Any

import jwt
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import DB, CurrentAdmin, CurrentCustomer, CurrentUser, RestaurantAccess
from app.community.service import (
    admin_user_ids,
    compute_submission_hash,
    create_notification,
    create_recipe_version,
    follower_user_ids,
    get_or_create_preferences,
    record_domain_event,
    restaurant_staff_user_ids,
    snapshot_recipe_version,
    transition_report_status,
    write_audit_log,
)
from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models import (
    AuditRecord,
    Branch,
    CommunityReport,
    CommunityReportCategory,
    CommunityReportStatus,
    CustomerAllergy,
    MenuItem,
    MenuItemStatus,
    MembershipRole,
    ModerationDecision,
    Notification,
    RecipeVersion,
    Restaurant,
    RestaurantMembership,
    RestaurantReportResponse,
    User,
    UserDishFollow,
    UserRestaurantFollow,
    UserRole,
    VerificationStatus,
)
from app.models.common import utcnow
from app.realtime.manager import ws_manager

router = APIRouter(tags=["community-intelligence"])

ALLOWED_EVIDENCE_MIMES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}
MAX_EVIDENCE_BYTES = 5 * 1024 * 1024


# ---------- Schemas ----------


class IngredientDeclIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    quantity_label: str = Field(default="", max_length=80)
    notes: str = ""


class CrossContactDeclIn(BaseModel):
    allergen_code: str
    level: str = "possible"
    kind: str = "other"
    description: str = ""
    ingredient: str = ""


class DishDeclarationUpdateIn(BaseModel):
    ingredients: list[IngredientDeclIn] = Field(default_factory=list)
    allergen_codes: list[str] = Field(default_factory=list)
    cross_contacts: list[CrossContactDeclIn] = Field(default_factory=list)
    preparation_notes: str = ""
    supplier_info: str = ""
    declaration_source: str = "restaurant"
    change_note: str = Field(min_length=3, max_length=500)
    availability_status: str | None = None
    expected_version: int | None = None


class CommunityReportIn(BaseModel):
    restaurant_id: int
    branch_id: int | None = None
    menu_item_id: int
    category: CommunityReportCategory
    visit_date: datetime | None = None
    order_details: str = Field(default="", max_length=500)
    relevant_allergens: list[str] = Field(default_factory=list)
    disclosed_ingredients: str = Field(default="", max_length=1000)
    cross_contact_discussed: bool | None = None
    experience_summary: str = Field(min_length=5, max_length=1000)
    written_feedback: str = Field(default="", max_length=2000)
    rating: int | None = Field(default=None, ge=1, le=5)
    evidence_filename: str = Field(default="", max_length=255)
    evidence_mime: str = Field(default="", max_length=100)
    evidence_size: int | None = Field(default=None, ge=0)
    is_public: bool = True
    share_allergen_context: bool = False
    consent_accepted: bool


class RestaurantResponseIn(BaseModel):
    action_type: str = Field(pattern="^(respond|confirm_ingredient|propose_correction|clarify_cross_contact|dispute)$")
    response_text: str = Field(min_length=3, max_length=2000)
    proposed_ingredients: list[IngredientDeclIn] | None = None
    proposed_allergens: list[str] | None = None
    proposed_cross_contact: list[CrossContactDeclIn] | None = None
    proposed_change_note: str = ""


class AdminModerationIn(BaseModel):
    decision: str = Field(pattern="^(approve|reject|request_info|escalate_dispute|flag|resolve)$")
    notes: str = Field(min_length=2, max_length=2000)
    flag_reason: str = ""


class NotificationPrefsIn(BaseModel):
    in_app_enabled: bool = True
    menu_updates_enabled: bool = True
    report_updates_enabled: bool = True
    moderation_alerts_enabled: bool = True
    followed_only: bool = True


# ---------- Helpers ----------


def _restaurant_for_user(
    db: Session, user: User, min_role: MembershipRole = MembershipRole.staff
) -> Restaurant:
    if user.role != UserRole.restaurant:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Restaurant account required.")
    m = db.scalar(select(RestaurantMembership).where(RestaurantMembership.user_id == user.id))
    if m is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No restaurant membership found.")
    order = {MembershipRole.staff: 0, MembershipRole.manager: 1, MembershipRole.owner: 2}
    if order[m.role] < order[min_role]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Requires restaurant {min_role.value} role.")
    r = db.get(Restaurant, m.restaurant_id)
    if r is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Restaurant not found.")
    return r


def _serialize_report(db: Session, r: CommunityReport, *, include_private: bool) -> dict[str, Any]:
    item = db.get(MenuItem, r.menu_item_id)
    rest = db.get(Restaurant, r.restaurant_id)
    branch = db.get(Branch, r.branch_id) if r.branch_id else None
    return {
        "id": r.id,
        "restaurant_id": r.restaurant_id,
        "restaurant_name": rest.name if rest else "",
        "branch_id": r.branch_id,
        "branch_name": branch.name if branch else "",
        "menu_item_id": r.menu_item_id,
        "dish_name": item.name if item else "",
        "category": r.category,
        "status": r.status,
        "visit_date": r.visit_date.isoformat() if r.visit_date else None,
        "order_details": r.order_details if include_private else "",
        "relevant_allergens": r.relevant_allergens if (include_private or r.share_allergen_context) else [],
        "disclosed_ingredients": r.disclosed_ingredients,
        "cross_contact_discussed": r.cross_contact_discussed,
        "experience_summary": r.experience_summary,
        "written_feedback": r.written_feedback,
        "rating": r.rating,
        "is_public": r.is_public,
        "share_allergen_context": r.share_allergen_context,
        "is_flagged": r.is_flagged,
        "flag_reason": r.flag_reason if include_private else "",
        "proposed_ingredients": r.proposed_ingredients,
        "proposed_allergens": r.proposed_allergens,
        "proposed_cross_contact": r.proposed_cross_contact,
        "proposed_change_note": r.proposed_change_note,
        "created_at": r.created_at.isoformat() if r.created_at else None,
        "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        "responses": [
            {
                "id": resp.id,
                "action_type": resp.action_type,
                "response_text": resp.response_text,
                "created_at": resp.created_at.isoformat() if resp.created_at else None,
            }
            for resp in r.responses
        ],
        "moderation_decisions": [
            {
                "id": md.id,
                "decision": md.decision,
                "previous_status": md.previous_status,
                "new_status": md.new_status,
                "notes": md.notes,
                "applied_recipe_version_id": md.applied_recipe_version_id,
                "created_at": md.created_at.isoformat() if md.created_at else None,
            }
            for md in r.moderation_decisions
        ]
        if include_private
        else [],
    }


def _dish_declaration_dict(db: Session, item: MenuItem) -> dict[str, Any]:
    v = db.scalar(
        select(RecipeVersion).where(
            RecipeVersion.menu_item_id == item.id, RecipeVersion.is_current.is_(True)
        )
    )
    return {
        "menu_item_id": item.id,
        "dish_name": item.name,
        "description": item.description,
        "category": item.category,
        "availability_status": item.status.value,
        "version_number": v.version_number if v else 0,
        "verification_status": v.verification_status.value if v else "unverified",
        "declaration_source": v.declaration_source if v else "restaurant",
        "preparation_notes": v.preparation_notes if v else "",
        "supplier_info": v.supplier_info if v else "",
        "change_note": v.change_note if v else "",
        "last_updated": v.updated_at.isoformat() if v and v.updated_at else None,
        "ingredients": [
            {"name": i.name, "quantity_label": i.quantity_label, "notes": i.notes}
            for i in (v.ingredients if v else [])
        ],
        "declared_allergens": sorted({ar.allergen.code for ar in (v.allergen_records if v else []) if ar.allergen}),
        "cross_contacts": [
            {
                "allergen_code": cc.allergen.code if cc.allergen else "",
                "level": cc.level.value,
                "kind": cc.kind.value,
                "status": cc.status.value,
                "description": cc.description,
                "ingredient": cc.ingredient,
            }
            for cc in (v.cross_contacts if v else [])
        ],
    }


# ---------- WebSocket ----------


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(default="")) -> None:
    raw_token = token
    if not raw_token:
        auth = websocket.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            raw_token = auth.split(" ", 1)[1].strip()
    if not raw_token:
        await websocket.close(code=1008)
        return
    try:
        payload = decode_access_token(raw_token)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        await websocket.close(code=1008)
        return

    with SessionLocal() as db:
        user = db.get(User, user_id)
        if user is None or not user.is_active:
            await websocket.close(code=1008)
            return
        rest_ids = set(
            db.scalars(
                select(RestaurantMembership.restaurant_id).where(RestaurantMembership.user_id == user.id)
            ).all()
        )
        role_val = user.role.value

    await ws_manager.connect(websocket, user_id=user_id, role=role_val, restaurant_ids=rest_ids)
    try:
        while True:
            msg = await websocket.receive_json()
            action = msg.get("action")
            room = str(msg.get("room", ""))
            if action == "ping":
                await websocket.send_json({"type": "pong"})
            elif action == "subscribe" and room:
                ok = await ws_manager.subscribe(websocket, room)
                await websocket.send_json({"type": "subscribed" if ok else "forbidden", "room": room})
            elif action == "unsubscribe" and room:
                await ws_manager.unsubscribe(websocket, room)
                await websocket.send_json({"type": "unsubscribed", "room": room})
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
    except Exception:
        await ws_manager.disconnect(websocket)


# ---------- Customer & Public Community Insights + Discovery ----------


@router.get("/community/restaurants/{restaurant_id}/dishes/{menu_item_id}/insights")
def dish_community_insights(
    restaurant_id: int,
    menu_item_id: int,
    user: CurrentUser,
    db: DB,
    filter_type: str = Query(default="all"),
) -> dict[str, Any]:
    rest = db.get(Restaurant, restaurant_id)
    item = db.get(MenuItem, menu_item_id)
    if rest is None or item is None or item.restaurant_id != restaurant_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dish not found.")

    decl = _dish_declaration_dict(db, item)
    reports = db.scalars(
        select(CommunityReport)
        .where(
            CommunityReport.restaurant_id == restaurant_id,
            CommunityReport.menu_item_id == menu_item_id,
            CommunityReport.is_public.is_(True),
            CommunityReport.is_flagged.is_(False),
        )
        .order_by(CommunityReport.created_at.desc())
    ).all()

    filtered = []
    for r in reports:
        if filter_type == "ingredient_concerns" and r.category not in ("missing_ingredient", "confirmed_ingredient", "outdated_menu", "info_mismatch"):
            continue
        if filter_type == "cross_contact_concerns" and r.category != "cross_contact_unclear":
            continue
        if filter_type == "restaurant_responses" and not r.responses:
            continue
        if filter_type == "verified_updates" and r.status not in (CommunityReportStatus.APPROVED.value, CommunityReportStatus.RESOLVED.value):
            continue
        filtered.append(_serialize_report(db, r, include_private=False))

    concerns: dict[str, int] = {}
    for r in reports:
        concerns[r.category] = concerns.get(r.category, 0) + 1

    disputed_count = sum(1 for r in reports if r.status == CommunityReportStatus.DISPUTED.value)
    under_review_count = sum(
        1 for r in reports if r.status in (CommunityReportStatus.SUBMITTED.value, CommunityReportStatus.UNDER_REVIEW.value, CommunityReportStatus.ADMIN_REVIEW_REQUIRED.value, CommunityReportStatus.CORRECTION_PROPOSED.value)
    )
    is_following_dish = db.scalar(
        select(UserDishFollow).where(UserDishFollow.user_id == user.id, UserDishFollow.menu_item_id == menu_item_id)
    ) is not None
    is_following_rest = db.scalar(
        select(UserRestaurantFollow).where(UserRestaurantFollow.user_id == user.id, UserRestaurantFollow.restaurant_id == restaurant_id)
    ) is not None

    return {
        "restaurant": {"id": rest.id, "name": rest.name, "cuisine": rest.cuisine},
        "dish": decl,
        "trust_labels": {
            "source_label": "Admin-verified" if decl["declaration_source"] == "admin" else "Restaurant-provided",
            "verification_label": "Verified" if decl["verification_status"] == "verified" else "Unverified",
            "has_disputed_reports": disputed_count > 0,
            "has_reports_under_review": under_review_count > 0,
            "safety_notice": "Diner notes and missing allergen info never prove a dish is safe.",
        },
        "community_summary": {
            "total_reports": len(reports),
            "disputed_count": disputed_count,
            "under_review_count": under_review_count,
            "commonly_reported_concerns": concerns,
        },
        "experiences": filtered,
        "is_following_dish": is_following_dish,
        "is_following_restaurant": is_following_rest,
    }


@router.get("/community/discovery")
def personalized_discovery(
    user: CurrentUser,
    db: DB,
    q: str = "",
    allergen: str = "",
    has_verified_info: bool = False,
    followed_only: bool = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> dict[str, Any]:
    user_allergen_codes = {
        ca.allergen.code
        for ca in db.scalars(select(CustomerAllergy).where(CustomerAllergy.user_id == user.id)).all()
        if ca.allergen
    }
    followed_rest_ids = set(
        db.scalars(select(UserRestaurantFollow.restaurant_id).where(UserRestaurantFollow.user_id == user.id)).all()
    )
    followed_dish_ids = set(
        db.scalars(select(UserDishFollow.menu_item_id).where(UserDishFollow.user_id == user.id)).all()
    )

    stmt = (
        select(MenuItem)
        .join(Restaurant, MenuItem.restaurant_id == Restaurant.id)
        .where(Restaurant.is_active.is_(True), MenuItem.status != MenuItemStatus.archived)
    )
    if q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where((MenuItem.name.ilike(like)) | (Restaurant.name.ilike(like)))
    if followed_only:
        stmt = stmt.where(
            (MenuItem.id.in_(followed_dish_ids or {-1})) | (MenuItem.restaurant_id.in_(followed_rest_ids or {-1}))
        )

    items = db.scalars(stmt.order_by(MenuItem.name)).all()
    results = []
    for item in items:
        decl = _dish_declaration_dict(db, item)
        if has_verified_info and decl["verification_status"] != "verified":
            continue
        if allergen.strip() and allergen.strip() not in decl["declared_allergens"]:
            continue
        rest = db.get(Restaurant, item.restaurant_id)
        report_count = db.scalar(
            select(func.count(CommunityReport.id)).where(
                CommunityReport.menu_item_id == item.id,
                CommunityReport.is_public.is_(True),
                CommunityReport.is_flagged.is_(False),
            )
        ) or 0
        matching_user_allergens = sorted(user_allergen_codes & set(decl["declared_allergens"]))
        results.append(
            {
                "restaurant_id": item.restaurant_id,
                "restaurant_name": rest.name if rest else "",
                "menu_item_id": item.id,
                "dish_name": item.name,
                "category": item.category,
                "availability_status": decl["availability_status"],
                "verification_status": decl["verification_status"],
                "last_updated": decl["last_updated"],
                "declared_allergens": decl["declared_allergens"],
                "matching_user_allergens": matching_user_allergens,
                "ingredient_count": len(decl["ingredients"]),
                "incomplete_warning": len(decl["ingredients"]) == 0 or decl["verification_status"] != "verified",
                "community_report_count": int(report_count),
                "is_following": item.id in followed_dish_ids or item.restaurant_id in followed_rest_ids,
            }
        )

    total = len(results)
    start = (page - 1) * page_size
    return {
        "items": results[start : start + page_size],
        "total": total,
        "page": page,
        "page_size": page_size,
        "disclaimer": "Missing allergen info or positive notes never prove a dish is safe.",
    }


@router.get("/community/follows")
def list_follows(user: CurrentUser, db: DB) -> dict[str, Any]:
    r_follows = db.scalars(select(UserRestaurantFollow).where(UserRestaurantFollow.user_id == user.id)).all()
    d_follows = db.scalars(select(UserDishFollow).where(UserDishFollow.user_id == user.id)).all()
    return {
        "restaurants": [
            {
                "restaurant_id": f.restaurant_id,
                "restaurant_name": (db.get(Restaurant, f.restaurant_id).name if db.get(Restaurant, f.restaurant_id) else ""),
                "is_favorite": f.is_favorite,
            }
            for f in r_follows
        ],
        "dishes": [
            {
                "menu_item_id": f.menu_item_id,
                "dish_name": (db.get(MenuItem, f.menu_item_id).name if db.get(MenuItem, f.menu_item_id) else ""),
                "restaurant_id": (db.get(MenuItem, f.menu_item_id).restaurant_id if db.get(MenuItem, f.menu_item_id) else None),
            }
            for f in d_follows
        ],
    }


@router.post("/community/follows/restaurants/{restaurant_id}")
def follow_restaurant(restaurant_id: int, user: CurrentUser, db: DB, is_favorite: bool = False) -> dict[str, Any]:
    if db.get(Restaurant, restaurant_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Restaurant not found.")
    existing = db.scalar(
        select(UserRestaurantFollow).where(
            UserRestaurantFollow.user_id == user.id, UserRestaurantFollow.restaurant_id == restaurant_id
        )
    )
    if existing is None:
        existing = UserRestaurantFollow(user_id=user.id, restaurant_id=restaurant_id, is_favorite=is_favorite)
        db.add(existing)
    else:
        existing.is_favorite = is_favorite
    db.commit()
    return {"following": True, "restaurant_id": restaurant_id, "is_favorite": existing.is_favorite}


@router.delete("/community/follows/restaurants/{restaurant_id}")
def unfollow_restaurant(restaurant_id: int, user: CurrentUser, db: DB) -> dict[str, Any]:
    existing = db.scalar(
        select(UserRestaurantFollow).where(
            UserRestaurantFollow.user_id == user.id, UserRestaurantFollow.restaurant_id == restaurant_id
        )
    )
    if existing:
        db.delete(existing)
        db.commit()
    return {"following": False, "restaurant_id": restaurant_id}


@router.post("/community/follows/dishes/{menu_item_id}")
def follow_dish(menu_item_id: int, user: CurrentUser, db: DB) -> dict[str, Any]:
    if db.get(MenuItem, menu_item_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dish not found.")
    existing = db.scalar(
        select(UserDishFollow).where(UserDishFollow.user_id == user.id, UserDishFollow.menu_item_id == menu_item_id)
    )
    if existing is None:
        db.add(UserDishFollow(user_id=user.id, menu_item_id=menu_item_id))
        db.commit()
    return {"following": True, "menu_item_id": menu_item_id}


@router.delete("/community/follows/dishes/{menu_item_id}")
def unfollow_dish(menu_item_id: int, user: CurrentUser, db: DB) -> dict[str, Any]:
    existing = db.scalar(
        select(UserDishFollow).where(UserDishFollow.user_id == user.id, UserDishFollow.menu_item_id == menu_item_id)
    )
    if existing:
        db.delete(existing)
        db.commit()
    return {"following": False, "menu_item_id": menu_item_id}


# ---------- Customer Experience Reports ----------


@router.post("/community/reports", status_code=status.HTTP_201_CREATED)
async def submit_community_report(data: CommunityReportIn, user: CurrentCustomer, db: DB) -> dict[str, Any]:
    if not data.consent_accepted:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Consent is required to submit a report.")
    item = db.get(MenuItem, data.menu_item_id)
    if item is None or item.restaurant_id != data.restaurant_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dish not found for this restaurant.")
    if data.branch_id is not None:
        branch = db.get(Branch, data.branch_id)
        if branch is None or branch.restaurant_id != data.restaurant_id:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid branch for this restaurant.")
    if data.evidence_mime and data.evidence_mime not in ALLOWED_EVIDENCE_MIMES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unsupported evidence file type.")
    if data.evidence_size is not None and data.evidence_size > MAX_EVIDENCE_BYTES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Evidence file exceeds 5 MB limit.")

    sub_hash = compute_submission_hash(user.id, item.id, data.category.value, data.experience_summary)
    recent_dup = db.scalar(
        select(CommunityReport).where(
            CommunityReport.submission_hash == sub_hash,
            CommunityReport.created_at >= utcnow() - timedelta(hours=24),
        )
    )
    if recent_dup is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Duplicate report already submitted within 24 hours.")

    current_v = db.scalar(
        select(RecipeVersion).where(RecipeVersion.menu_item_id == item.id, RecipeVersion.is_current.is_(True))
    )
    rep = CommunityReport(
        restaurant_id=data.restaurant_id,
        branch_id=data.branch_id or item.branch_id,
        menu_item_id=item.id,
        recipe_version_id=current_v.id if current_v else None,
        customer_id=user.id,
        category=data.category.value,
        status=CommunityReportStatus.SUBMITTED.value,
        visit_date=data.visit_date,
        order_details=data.order_details,
        relevant_allergens=data.relevant_allergens,
        disclosed_ingredients=data.disclosed_ingredients,
        cross_contact_discussed=data.cross_contact_discussed,
        experience_summary=data.experience_summary,
        written_feedback=data.written_feedback,
        rating=data.rating,
        evidence_filename=data.evidence_filename,
        evidence_mime=data.evidence_mime,
        evidence_size=data.evidence_size,
        is_public=data.is_public,
        share_allergen_context=data.share_allergen_context,
        consent_accepted=data.consent_accepted,
        submission_hash=sub_hash,
    )
    db.add(rep)
    db.flush()

    ev = record_domain_event(
        db,
        event_type="CUSTOMER_REPORT_SUBMITTED",
        actor=user,
        restaurant_id=data.restaurant_id,
        menu_item_id=item.id,
        report_id=rep.id,
        payload={"category": rep.category, "dish_name": item.name, "status": rep.status},
    )
    write_audit_log(
        db,
        actor=user,
        action="community_report_submitted",
        entity_type="community_report",
        entity_id=rep.id,
        restaurant_id=data.restaurant_id,
        new_value={"category": rep.category, "status": rep.status, "menu_item_id": item.id},
        related_event_id=ev.event_id,
    )

    staff_ids = restaurant_staff_user_ids(db, data.restaurant_id)
    for uid in staff_ids:
        create_notification(
            db,
            user_id=uid,
            event_type="CUSTOMER_REPORT_SUBMITTED",
            title=f"New customer report for {item.name}",
            message=f"Category: {rep.category}. Please review and respond.",
            link_url="/dashboard/feedback",
            entity_type="community_report",
            entity_id=rep.id,
            category="report",
        )
    adm_ids = admin_user_ids(db)
    for uid in adm_ids:
        create_notification(
            db,
            user_id=uid,
            event_type="CUSTOMER_REPORT_SUBMITTED",
            title=f"Moderation queue: report on {item.name}",
            message=f"A customer submitted a {rep.category} experience report.",
            link_url="/admin",
            entity_type="community_report",
            entity_id=rep.id,
            category="moderation",
        )
    db.commit()
    db.refresh(rep)

    await ws_manager.broadcast_event(
        ev,
        target_rooms={f"restaurant:{data.restaurant_id}", "role:admin"},
        target_user_ids=staff_ids | adm_ids,
    )
    return _serialize_report(db, rep, include_private=True)


@router.get("/community/reports/mine")
def my_community_reports(
    user: CurrentCustomer,
    db: DB,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> dict[str, Any]:
    rows = db.scalars(
        select(CommunityReport)
        .where(CommunityReport.customer_id == user.id)
        .order_by(CommunityReport.created_at.desc())
    ).all()
    start = (page - 1) * page_size
    return {
        "items": [_serialize_report(db, r, include_private=True) for r in rows[start : start + page_size]],
        "total": len(rows),
        "page": page,
        "page_size": page_size,
    }


# ---------- Restaurant Staff / Manager Endpoints ----------


@router.get("/community/restaurant/reports")
def restaurant_community_reports(
    user: CurrentUser,
    db: DB,
    status_filter: str = "",
    category: str = "",
    menu_item_id: int | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> dict[str, Any]:
    rest = _restaurant_for_user(db, user, MembershipRole.staff)
    stmt = select(CommunityReport).where(CommunityReport.restaurant_id == rest.id)
    if status_filter:
        stmt = stmt.where(CommunityReport.status == status_filter)
    if category:
        stmt = stmt.where(CommunityReport.category == category)
    if menu_item_id is not None:
        stmt = stmt.where(CommunityReport.menu_item_id == menu_item_id)
    rows = db.scalars(stmt.order_by(CommunityReport.created_at.desc())).all()
    start = (page - 1) * page_size
    return {
        "items": [_serialize_report(db, r, include_private=True) for r in rows[start : start + page_size]],
        "total": len(rows),
        "page": page,
        "page_size": page_size,
    }


@router.post("/community/restaurant/reports/{report_id}/respond")
async def restaurant_respond_to_report(
    report_id: int,
    data: RestaurantResponseIn,
    user: CurrentUser,
    db: DB,
) -> dict[str, Any]:
    rest = _restaurant_for_user(db, user, MembershipRole.manager)
    rep = db.get(CommunityReport, report_id)
    if rep is None or rep.restaurant_id != rest.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found for your restaurant.")

    proposed_payload: dict[str, Any] | None = None
    if data.action_type == "propose_correction":
        new_status = CommunityReportStatus.CORRECTION_PROPOSED
        rep.proposed_ingredients = [i.model_dump() for i in (data.proposed_ingredients or [])]
        rep.proposed_allergens = data.proposed_allergens or []
        rep.proposed_cross_contact = [c.model_dump() for c in (data.proposed_cross_contact or [])]
        rep.proposed_change_note = data.proposed_change_note or data.response_text
        proposed_payload = {
            "ingredients": rep.proposed_ingredients,
            "allergens": rep.proposed_allergens,
            "cross_contact": rep.proposed_cross_contact,
            "change_note": rep.proposed_change_note,
        }
        event_type = "CORRECTION_PROPOSED"
    elif data.action_type == "dispute":
        new_status = CommunityReportStatus.DISPUTED
        event_type = "INFORMATION_DISPUTED"
    else:
        new_status = CommunityReportStatus.RESTAURANT_RESPONDED
        event_type = "RESTAURANT_RESPONSE_SUBMITTED"

    prev_status = transition_report_status(rep, new_status)
    resp = RestaurantReportResponse(
        report_id=rep.id,
        restaurant_id=rest.id,
        responder_id=user.id,
        action_type=data.action_type,
        response_text=data.response_text,
        proposed_payload=proposed_payload,
    )
    db.add(resp)
    db.flush()

    ev = record_domain_event(
        db,
        event_type=event_type,
        actor=user,
        restaurant_id=rest.id,
        menu_item_id=rep.menu_item_id,
        report_id=rep.id,
        payload={"action_type": data.action_type, "status": rep.status},
    )
    write_audit_log(
        db,
        actor=user,
        action=f"restaurant_{data.action_type}",
        entity_type="community_report",
        entity_id=rep.id,
        restaurant_id=rest.id,
        previous_value={"status": prev_status},
        new_value={"status": rep.status, "action_type": data.action_type},
        reason=data.response_text,
        approval_status=rep.status,
        related_event_id=ev.event_id,
    )

    target_users: set[int] = set()
    if rep.customer_id:
        target_users.add(rep.customer_id)
        create_notification(
            db,
            user_id=rep.customer_id,
            event_type=event_type,
            title="Restaurant responded to your report",
            message=data.response_text[:200],
            link_url="/community",
            entity_type="community_report",
            entity_id=rep.id,
            category="report",
        )
    adm_ids = admin_user_ids(db)
    target_users |= adm_ids
    for uid in adm_ids:
        create_notification(
            db,
            user_id=uid,
            event_type=event_type,
            title=f"{rest.name}: {data.action_type.replace('_', ' ')}",
            message=f"Report #{rep.id} transitioned to {rep.status}.",
            link_url="/admin",
            entity_type="community_report",
            entity_id=rep.id,
            category="moderation",
        )
    db.commit()
    db.refresh(rep)

    await ws_manager.broadcast_event(
        ev,
        target_rooms={f"restaurant:{rest.id}", "role:admin", f"public:dish:{rep.menu_item_id}"},
        target_user_ids=target_users,
    )
    return _serialize_report(db, rep, include_private=True)


@router.put("/community/restaurant/menu/{menu_item_id}/declaration")
async def restaurant_update_declaration(
    menu_item_id: int,
    data: DishDeclarationUpdateIn,
    user: CurrentUser,
    db: DB,
) -> dict[str, Any]:
    rest = _restaurant_for_user(db, user, MembershipRole.manager)
    item = db.get(MenuItem, menu_item_id)
    if item is None or item.restaurant_id != rest.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Menu item not found for your restaurant.")

    if data.availability_status and data.availability_status in MenuItemStatus._value2member_map_:
        item.status = MenuItemStatus(data.availability_status)

    new_v, prev_snap = create_recipe_version(
        db,
        item=item,
        actor=user,
        ingredients=[i.model_dump() for i in data.ingredients],
        allergen_codes=data.allergen_codes,
        cross_contacts=[c.model_dump() for c in data.cross_contacts],
        change_note=data.change_note,
        preparation_notes=data.preparation_notes,
        supplier_info=data.supplier_info,
        declaration_source=data.declaration_source,
        verified=False,
        expected_version=data.expected_version,
    )

    ev = record_domain_event(
        db,
        event_type="DISH_INGREDIENTS_UPDATED",
        actor=user,
        restaurant_id=rest.id,
        menu_item_id=item.id,
        payload={"version_number": new_v.version_number, "dish_name": item.name},
    )
    write_audit_log(
        db,
        actor=user,
        action="dish_declaration_updated",
        entity_type="menu_item",
        entity_id=item.id,
        restaurant_id=rest.id,
        previous_value=prev_snap,
        new_value=snapshot_recipe_version(db, new_v),
        reason=data.change_note,
        approval_status="unverified",
        related_event_id=ev.event_id,
    )

    adm_ids = admin_user_ids(db)
    fol_ids = follower_user_ids(db, rest.id, item.id)
    for uid in adm_ids:
        create_notification(
            db,
            user_id=uid,
            event_type="DISH_INGREDIENTS_UPDATED",
            title=f"{rest.name} updated {item.name}",
            message=f"Version {new_v.version_number} pending verification: {data.change_note}",
            link_url="/admin",
            entity_type="menu_item",
            entity_id=item.id,
            category="moderation",
        )
    for uid in fol_ids:
        create_notification(
            db,
            user_id=uid,
            event_type="DISH_INGREDIENTS_UPDATED",
            title=f"Menu update at {rest.name}: {item.name}",
            message=f"Updated ingredients/allergens: {data.change_note}",
            link_url="/community",
            entity_type="menu_item",
            entity_id=item.id,
            category="menu",
        )
    db.commit()

    await ws_manager.broadcast_event(
        ev,
        target_rooms={
            f"restaurant:{rest.id}",
            "role:admin",
            f"public:restaurant:{rest.id}",
            f"public:dish:{item.id}",
        },
        target_user_ids=adm_ids | fol_ids,
    )
    return _dish_declaration_dict(db, item)


@router.get("/community/restaurant/menu/{menu_item_id}/history")
def restaurant_dish_history(
    menu_item_id: int,
    user: CurrentUser,
    db: DB,
) -> dict[str, Any]:
    rest = _restaurant_for_user(db, user, MembershipRole.staff)
    item = db.get(MenuItem, menu_item_id)
    if item is None or item.restaurant_id != rest.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Menu item not found for your restaurant.")
    versions = db.scalars(
        select(RecipeVersion)
        .where(RecipeVersion.menu_item_id == item.id)
        .order_by(RecipeVersion.version_number.desc())
    ).all()
    audits = db.scalars(
        select(AuditRecord)
        .where(AuditRecord.restaurant_id == rest.id, AuditRecord.entity_id == item.id)
        .order_by(AuditRecord.created_at.desc())
        .limit(50)
    ).all()
    return {
        "menu_item_id": item.id,
        "dish_name": item.name,
        "versions": [snapshot_recipe_version(db, v) for v in versions],
        "audit_logs": [
            {
                "id": a.id,
                "action": a.action,
                "user_role": a.user_role,
                "reason": a.reason,
                "approval_status": a.approval_status,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in audits
        ],
    }


@router.get("/community/restaurant/analytics")
def restaurant_feedback_analytics(
    user: CurrentUser,
    db: DB,
    menu_item_id: int | None = None,
    category: str = "",
    status_filter: str = "",
    days: Annotated[int, Query(ge=1, le=365)] = 90,
) -> dict[str, Any]:
    rest = _restaurant_for_user(db, user, MembershipRole.staff)
    since = utcnow() - timedelta(days=days)
    stmt = select(CommunityReport).where(
        CommunityReport.restaurant_id == rest.id,
        CommunityReport.created_at >= since,
    )
    if menu_item_id is not None:
        stmt = stmt.where(CommunityReport.menu_item_id == menu_item_id)
    if category:
        stmt = stmt.where(CommunityReport.category == category)
    if status_filter:
        stmt = stmt.where(CommunityReport.status == status_filter)
    reports = db.scalars(stmt).all()

    by_dish: dict[str, int] = {}
    by_category: dict[str, int] = {}
    by_status: dict[str, int] = {}
    for r in reports:
        item = db.get(MenuItem, r.menu_item_id)
        d_name = item.name if item else f"Dish #{r.menu_item_id}"
        by_dish[d_name] = by_dish.get(d_name, 0) + 1
        by_category[r.category] = by_category.get(r.category, 0) + 1
        by_status[r.status] = by_status.get(r.status, 0) + 1

    recent_changes = db.scalars(
        select(AuditRecord)
        .where(AuditRecord.restaurant_id == rest.id, AuditRecord.entity_type == "menu_item")
        .order_by(AuditRecord.created_at.desc())
        .limit(10)
    ).all()

    return {
        "restaurant_id": rest.id,
        "window_days": days,
        "total_reports": len(reports),
        "pending_responses": sum(
            by_status.get(s, 0)
            for s in (CommunityReportStatus.SUBMITTED.value, CommunityReportStatus.UNDER_REVIEW.value)
        ),
        "resolved_reports": sum(
            by_status.get(s, 0)
            for s in (CommunityReportStatus.APPROVED.value, CommunityReportStatus.RESOLVED.value)
        ),
        "disputed_reports": by_status.get(CommunityReportStatus.DISPUTED.value, 0),
        "by_dish": by_dish,
        "by_category": by_category,
        "by_status": by_status,
        "recent_menu_changes": [
            {
                "id": a.id,
                "action": a.action,
                "entity_id": a.entity_id,
                "reason": a.reason,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in recent_changes
        ],
    }


# ---------- Admin Moderation, Shared Updates & Audit ----------


@router.get("/community/admin/reports")
def admin_list_reports(
    _: CurrentAdmin,
    db: DB,
    status_filter: str = "",
    category: str = "",
    restaurant_id: int | None = None,
    flagged_only: bool = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 30,
) -> dict[str, Any]:
    stmt = select(CommunityReport)
    if status_filter:
        stmt = stmt.where(CommunityReport.status == status_filter)
    if category:
        stmt = stmt.where(CommunityReport.category == category)
    if restaurant_id is not None:
        stmt = stmt.where(CommunityReport.restaurant_id == restaurant_id)
    if flagged_only:
        stmt = stmt.where(CommunityReport.is_flagged.is_(True))
    rows = db.scalars(stmt.order_by(CommunityReport.created_at.desc())).all()
    start = (page - 1) * page_size
    return {
        "items": [_serialize_report(db, r, include_private=True) for r in rows[start : start + page_size]],
        "total": len(rows),
        "page": page,
        "page_size": page_size,
    }


@router.post("/community/admin/reports/{report_id}/moderate")
async def admin_moderate_report(
    report_id: int,
    data: AdminModerationIn,
    admin: CurrentAdmin,
    db: DB,
) -> dict[str, Any]:
    rep = db.get(CommunityReport, report_id)
    if rep is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found.")
    if data.decision == "approve" and rep.reviewed_by_id == admin.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You cannot approve your own review recommendation.")

    decision_to_status = {
        "approve": CommunityReportStatus.APPROVED,
        "reject": CommunityReportStatus.REJECTED,
        "request_info": CommunityReportStatus.UNDER_REVIEW,
        "escalate_dispute": CommunityReportStatus.ADMIN_REVIEW_REQUIRED,
        "flag": CommunityReportStatus.REJECTED,
        "resolve": CommunityReportStatus.RESOLVED,
    }
    target_status = decision_to_status[data.decision]
    prev_status = transition_report_status(rep, target_status)
    if data.decision == "flag":
        rep.is_flagged = True
        rep.flag_reason = data.flag_reason or data.notes

    applied_version_id: int | None = None
    event_type = "INFORMATION_APPROVED" if data.decision == "approve" else (
        "INFORMATION_REJECTED" if data.decision == "reject" else "INFORMATION_DISPUTED"
    )
    item = db.get(MenuItem, rep.menu_item_id)
    if data.decision == "approve" and item is not None and (
        rep.proposed_ingredients is not None or rep.proposed_allergens is not None
    ):
        new_v, prev_snap = create_recipe_version(
            db,
            item=item,
            actor=admin,
            ingredients=rep.proposed_ingredients or [],
            allergen_codes=rep.proposed_allergens or [],
            cross_contacts=rep.proposed_cross_contact or [],
            change_note=rep.proposed_change_note or data.notes,
            declaration_source="admin_verified",
            verified=True,
        )
        applied_version_id = new_v.id
        write_audit_log(
            db,
            actor=admin,
            action="approved_correction_applied",
            entity_type="menu_item",
            entity_id=item.id,
            restaurant_id=rep.restaurant_id,
            previous_value=prev_snap,
            new_value=snapshot_recipe_version(db, new_v),
            reason=data.notes,
            approval_status="APPROVED",
        )

    md = ModerationDecision(
        report_id=rep.id,
        admin_id=admin.id,
        decision=data.decision,
        previous_status=prev_status,
        new_status=rep.status,
        notes=data.notes,
        applied_recipe_version_id=applied_version_id,
    )
    db.add(md)

    ev = record_domain_event(
        db,
        event_type=event_type,
        actor=admin,
        restaurant_id=rep.restaurant_id,
        menu_item_id=rep.menu_item_id,
        report_id=rep.id,
        payload={"decision": data.decision, "status": rep.status, "applied_recipe_version_id": applied_version_id},
    )
    write_audit_log(
        db,
        actor=admin,
        action=f"admin_moderation_{data.decision}",
        entity_type="community_report",
        entity_id=rep.id,
        restaurant_id=rep.restaurant_id,
        previous_value={"status": prev_status},
        new_value={"status": rep.status, "applied_recipe_version_id": applied_version_id},
        reason=data.notes,
        approval_status=rep.status,
        related_event_id=ev.event_id,
    )

    staff_ids = restaurant_staff_user_ids(db, rep.restaurant_id)
    fol_ids = follower_user_ids(db, rep.restaurant_id, rep.menu_item_id) if data.decision == "approve" else set()
    notify_targets = set(staff_ids) | fol_ids
    if rep.customer_id:
        notify_targets.add(rep.customer_id)

    for uid in staff_ids:
        create_notification(
            db,
            user_id=uid,
            event_type=event_type,
            title=f"Admin {data.decision} on report #{rep.id}",
            message=data.notes[:200],
            link_url="/dashboard/feedback",
            entity_type="community_report",
            entity_id=rep.id,
            category="moderation",
        )
    if rep.customer_id:
        create_notification(
            db,
            user_id=rep.customer_id,
            event_type=event_type,
            title=f"Update on your report #{rep.id}: {rep.status}",
            message=data.notes[:200],
            link_url="/community",
            entity_type="community_report",
            entity_id=rep.id,
            category="report",
        )
    for uid in fol_ids:
        if uid != rep.customer_id:
            create_notification(
                db,
                user_id=uid,
                event_type=event_type,
                title=f"Verified dish update: {item.name if item else 'Menu item'}",
                message=data.notes[:200],
                link_url="/community",
                entity_type="menu_item",
                entity_id=rep.menu_item_id,
                category="menu",
            )
    db.commit()
    db.refresh(rep)

    await ws_manager.broadcast_event(
        ev,
        target_rooms={
            f"restaurant:{rep.restaurant_id}",
            "role:admin",
            f"public:restaurant:{rep.restaurant_id}",
            f"public:dish:{rep.menu_item_id}",
        },
        target_user_ids=notify_targets,
    )
    return _serialize_report(db, rep, include_private=True)


@router.put("/community/admin/restaurants/{restaurant_id}/menu/{menu_item_id}/declaration")
async def admin_update_shared_declaration(
    restaurant_id: int,
    menu_item_id: int,
    data: DishDeclarationUpdateIn,
    admin: CurrentAdmin,
    db: DB,
) -> dict[str, Any]:
    item = db.get(MenuItem, menu_item_id)
    if item is None or item.restaurant_id != restaurant_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Menu item not found.")

    new_v, prev_snap = create_recipe_version(
        db,
        item=item,
        actor=admin,
        ingredients=[i.model_dump() for i in data.ingredients],
        allergen_codes=data.allergen_codes,
        cross_contacts=[c.model_dump() for c in data.cross_contacts],
        change_note=data.change_note,
        preparation_notes=data.preparation_notes,
        supplier_info=data.supplier_info,
        declaration_source="admin",
        verified=True,
        expected_version=data.expected_version,
    )
    ev = record_domain_event(
        db,
        event_type="DISH_INGREDIENTS_UPDATED",
        actor=admin,
        restaurant_id=restaurant_id,
        menu_item_id=item.id,
        payload={"version_number": new_v.version_number, "updated_by": "admin"},
    )
    write_audit_log(
        db,
        actor=admin,
        action="admin_shared_declaration_updated",
        entity_type="menu_item",
        entity_id=item.id,
        restaurant_id=restaurant_id,
        previous_value=prev_snap,
        new_value=snapshot_recipe_version(db, new_v),
        reason=data.change_note,
        approval_status="APPROVED",
        related_event_id=ev.event_id,
    )

    staff_ids = restaurant_staff_user_ids(db, restaurant_id)
    fol_ids = follower_user_ids(db, restaurant_id, item.id)
    for uid in staff_ids:
        create_notification(
            db,
            user_id=uid,
            event_type="DISH_INGREDIENTS_UPDATED",
            title=f"Admin updated {item.name} declaration",
            message=data.change_note,
            link_url="/dashboard/menu",
            entity_type="menu_item",
            entity_id=item.id,
            category="moderation",
        )
    for uid in fol_ids:
        create_notification(
            db,
            user_id=uid,
            event_type="DISH_INGREDIENTS_UPDATED",
            title=f"Verified allergen update: {item.name}",
            message=data.change_note,
            link_url="/community",
            entity_type="menu_item",
            entity_id=item.id,
            category="menu",
        )
    db.commit()

    await ws_manager.broadcast_event(
        ev,
        target_rooms={
            f"restaurant:{restaurant_id}",
            "role:admin",
            f"public:restaurant:{restaurant_id}",
            f"public:dish:{item.id}",
        },
        target_user_ids=staff_ids | fol_ids,
    )
    return _dish_declaration_dict(db, item)


@router.get("/community/admin/audit")
def admin_audit_history(
    _: CurrentAdmin,
    db: DB,
    entity_type: str = "",
    restaurant_id: int | None = None,
    action: str = "",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 30,
) -> dict[str, Any]:
    stmt = select(AuditRecord)
    if entity_type:
        stmt = stmt.where(AuditRecord.entity_type == entity_type)
    if restaurant_id is not None:
        stmt = stmt.where(AuditRecord.restaurant_id == restaurant_id)
    if action:
        stmt = stmt.where(AuditRecord.action == action)
    rows = db.scalars(stmt.order_by(AuditRecord.created_at.desc())).all()
    start = (page - 1) * page_size
    return {
        "items": [
            {
                "id": a.id,
                "restaurant_id": a.restaurant_id,
                "actor_id": a.actor_id,
                "user_role": a.user_role,
                "action": a.action,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "previous_value": a.previous_value,
                "new_value": a.new_value,
                "reason": a.reason,
                "approval_status": a.approval_status,
                "related_event_id": a.related_event_id,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in rows[start : start + page_size]
        ],
        "total": len(rows),
        "page": page,
        "page_size": page_size,
    }


# ---------- Notifications & Preferences ----------


@router.get("/community/notifications")
def list_notifications(
    user: CurrentUser,
    db: DB,
    unread_only: bool = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> dict[str, Any]:
    stmt = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    rows = db.scalars(stmt.order_by(Notification.created_at.desc())).all()
    start = (page - 1) * page_size
    return {
        "items": [
            {
                "id": n.id,
                "event_type": n.event_type,
                "title": n.title,
                "message": n.message,
                "link_url": n.link_url,
                "entity_type": n.entity_type,
                "entity_id": n.entity_id,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in rows[start : start + page_size]
        ],
        "total": len(rows),
        "unread_count": sum(1 for n in rows if not n.is_read),
    }


@router.get("/community/notifications/unread-count")
def unread_notification_count(user: CurrentUser, db: DB) -> dict[str, int]:
    count = db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == user.id, Notification.is_read.is_(False)
        )
    ) or 0
    return {"unread_count": int(count)}


@router.post("/community/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, user: CurrentUser, db: DB) -> dict[str, Any]:
    n = db.get(Notification, notification_id)
    if n is None or n.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found.")
    if not n.is_read:
        n.is_read = True
        n.read_at = utcnow()
        db.commit()
    return {"id": n.id, "is_read": True}


@router.post("/community/notifications/read-all")
def mark_all_notifications_read(user: CurrentUser, db: DB) -> dict[str, Any]:
    rows = db.scalars(
        select(Notification).where(Notification.user_id == user.id, Notification.is_read.is_(False))
    ).all()
    now = utcnow()
    for n in rows:
        n.is_read = True
        n.read_at = now
    db.commit()
    return {"marked_read": len(rows)}


@router.get("/community/notifications/preferences")
def get_notification_preferences(user: CurrentUser, db: DB) -> dict[str, bool]:
    pref = get_or_create_preferences(db, user.id)
    db.commit()
    return {
        "in_app_enabled": pref.in_app_enabled,
        "menu_updates_enabled": pref.menu_updates_enabled,
        "report_updates_enabled": pref.report_updates_enabled,
        "moderation_alerts_enabled": pref.moderation_alerts_enabled,
        "followed_only": pref.followed_only,
    }


@router.put("/community/notifications/preferences")
def update_notification_preferences(data: NotificationPrefsIn, user: CurrentUser, db: DB) -> dict[str, bool]:
    pref = get_or_create_preferences(db, user.id)
    pref.in_app_enabled = data.in_app_enabled
    pref.menu_updates_enabled = data.menu_updates_enabled
    pref.report_updates_enabled = data.report_updates_enabled
    pref.moderation_alerts_enabled = data.moderation_alerts_enabled
    pref.followed_only = data.followed_only
    db.commit()
    return {
        "in_app_enabled": pref.in_app_enabled,
        "menu_updates_enabled": pref.menu_updates_enabled,
        "report_updates_enabled": pref.report_updates_enabled,
        "moderation_alerts_enabled": pref.moderation_alerts_enabled,
        "followed_only": pref.followed_only,
    }
