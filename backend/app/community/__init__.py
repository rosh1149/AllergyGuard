"""Core domain services for AllergyGuard Community Intelligence:
- Immutable RecipeVersion updates with optimistic concurrency control
- Append-only AuditRecord logging
- Preference-aware PostgreSQL Notifications
- Strict 9-state CommunityReport status transitions
- Transactional DomainEvent recording (broadcast only after db.commit())
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    VALID_REPORT_TRANSITIONS,
    Allergen,
    AllergenRecord,
    AuditRecord,
    CommunityReport,
    CommunityReportStatus,
    CrossContactKind,
    CrossContactLevel,
    CrossContactRecord,
    CrossContactStatus,
    DomainEvent,
    IngredientRecord,
    MenuItem,
    Notification,
    NotificationPreference,
    RestaurantMembership,
    User,
    UserDishFollow,
    UserRestaurantFollow,
    UserRole,
    VerificationStatus,
)
from app.models.common import utcnow
from app.models.restaurant import RecipeVersion


def write_audit_log(
    db: Session,
    *,
    actor: User | None,
    action: str,
    entity_type: str,
    entity_id: int | None,
    restaurant_id: int | None = None,
    previous_value: dict[str, Any] | None = None,
    new_value: dict[str, Any] | None = None,
    reason: str = "",
    approval_status: str = "",
    related_event_id: str = "",
    details: dict[str, Any] | None = None,
) -> AuditRecord:
    rec = AuditRecord(
        restaurant_id=restaurant_id,
        actor_id=actor.id if actor else None,
        user_role=actor.role.value if actor else "",
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        previous_value=previous_value,
        new_value=new_value,
        reason=reason,
        approval_status=approval_status,
        related_event_id=related_event_id,
        details=details or {},
    )
    db.add(rec)
    return rec


def get_or_create_preferences(db: Session, user_id: int) -> NotificationPreference:
    pref = db.scalar(select(NotificationPreference).where(NotificationPreference.user_id == user_id))
    if pref is None:
        pref = NotificationPreference(user_id=user_id)
        db.add(pref)
        db.flush()
    return pref


def create_notification(
    db: Session,
    *,
    user_id: int,
    event_type: str,
    title: str,
    message: str,
    link_url: str = "",
    entity_type: str = "",
    entity_id: int | None = None,
    category: str = "general",  # menu | report | moderation | general
) -> Notification | None:
    pref = get_or_create_preferences(db, user_id)
    if not pref.in_app_enabled:
        return None
    if category == "menu" and not pref.menu_updates_enabled:
        return None
    if category == "report" and not pref.report_updates_enabled:
        return None
    if category == "moderation" and not pref.moderation_alerts_enabled:
        return None
    n = Notification(
        user_id=user_id,
        event_type=event_type,
        title=title[:200],
        message=message,
        link_url=link_url[:300],
        entity_type=entity_type[:60],
        entity_id=entity_id,
    )
    db.add(n)
    return n


def record_domain_event(
    db: Session,
    *,
    event_type: str,
    actor: User | None,
    restaurant_id: int | None = None,
    menu_item_id: int | None = None,
    report_id: int | None = None,
    payload: dict[str, Any] | None = None,
) -> DomainEvent:
    ev = DomainEvent(
        event_id=uuid.uuid4().hex,
        event_type=event_type,
        restaurant_id=restaurant_id,
        menu_item_id=menu_item_id,
        report_id=report_id,
        actor_id=actor.id if actor else None,
        actor_role=actor.role.value if actor else "",
        payload=payload or {},
    )
    db.add(ev)
    db.flush()
    return ev


def snapshot_recipe_version(db: Session, v: RecipeVersion | None) -> dict[str, Any] | None:
    if v is None:
        return None
    return {
        "version_id": v.id,
        "version_number": v.version_number,
        "verification_status": v.verification_status.value,
        "ingredients": [
            {"name": i.name, "quantity_label": i.quantity_label, "notes": i.notes}
            for i in v.ingredients
        ],
        "allergens": sorted({ar.allergen.code for ar in v.allergen_records if ar.allergen}),
        "cross_contacts": [
            {
                "allergen_code": cc.allergen.code if cc.allergen else "",
                "level": cc.level.value,
                "kind": cc.kind.value,
                "description": cc.description,
            }
            for cc in v.cross_contacts
        ],
        "preparation_notes": v.preparation_notes,
        "supplier_info": v.supplier_info,
        "declaration_source": v.declaration_source,
        "change_note": v.change_note,
    }


def create_recipe_version(
    db: Session,
    *,
    item: MenuItem,
    actor: User,
    ingredients: list[dict[str, str]],
    allergen_codes: list[str],
    cross_contacts: list[dict[str, str]],
    change_note: str,
    preparation_notes: str = "",
    supplier_info: str = "",
    declaration_source: str = "restaurant",
    verified: bool = False,
    expected_version: int | None = None,
) -> tuple[RecipeVersion, dict[str, Any] | None]:
    current = db.scalar(
        select(RecipeVersion).where(
            RecipeVersion.menu_item_id == item.id, RecipeVersion.is_current.is_(True)
        )
    )
    if expected_version is not None and current is not None and current.version_number != expected_version:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Concurrent update detected: dish is now at version {current.version_number} (expected {expected_version}). Refresh and retry.",
        )
    prev_snapshot = snapshot_recipe_version(db, current)
    next_num = (current.version_number + 1) if current else 1
    if current is not None:
        current.is_current = False

    ver_status = VerificationStatus.verified if verified else VerificationStatus.unverified
    new_v = RecipeVersion(
        menu_item_id=item.id,
        version_number=next_num,
        is_current=True,
        verification_status=ver_status,
        change_note=change_note,
        preparation_notes=preparation_notes,
        supplier_info=supplier_info,
        declaration_source=declaration_source,
        cross_contact_reviewed=bool(cross_contacts) or verified,
        created_by_id=actor.id,
        verified_by_id=actor.id if verified else None,
        verified_at=utcnow() if verified else None,
    )
    db.add(new_v)
    db.flush()

    for ing in ingredients:
        name = (ing.get("name") or "").strip()
        if not name:
            continue
        db.add(
            IngredientRecord(
                recipe_version_id=new_v.id,
                name=name[:200],
                quantity_label=(ing.get("quantity_label") or "")[:80],
                notes=ing.get("notes") or "",
            )
        )

    allergen_by_code = {a.code: a for a in db.scalars(select(Allergen)).all()}
    for code in sorted(set(allergen_codes)):
        al = allergen_by_code.get(code)
        if al is not None:
            db.add(
                AllergenRecord(
                    recipe_version_id=new_v.id,
                    allergen_id=al.id,
                    evidence="Declared in recipe version",
                )
            )

    for cc in cross_contacts:
        al = allergen_by_code.get(cc.get("allergen_code", ""))
        if al is None:
            continue
        level_val = cc.get("level", "possible")
        kind_val = cc.get("kind", "other")
        db.add(
            CrossContactRecord(
                recipe_version_id=new_v.id,
                allergen_id=al.id,
                level=CrossContactLevel(level_val) if level_val in CrossContactLevel._value2member_map_ else CrossContactLevel.possible,
                kind=CrossContactKind(kind_val) if kind_val in CrossContactKind._value2member_map_ else CrossContactKind.other,
                status=CrossContactStatus.verified if verified else CrossContactStatus.reported,
                description=cc.get("description") or "",
                ingredient=cc.get("ingredient") or "",
            )
        )
    db.flush()
    db.refresh(new_v)
    return new_v, prev_snapshot


def transition_report_status(report: CommunityReport, new_status: CommunityReportStatus) -> str:
    current = CommunityReportStatus(report.status)
    if current == new_status:
        return current.value
    allowed = VALID_REPORT_TRANSITIONS.get(current, set())
    if new_status not in allowed:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Invalid status transition from {current.value} to {new_status.value}.",
        )
    report.status = new_status.value
    return current.value


def restaurant_staff_user_ids(db: Session, restaurant_id: int) -> set[int]:
    rows = db.scalars(
        select(RestaurantMembership.user_id).where(RestaurantMembership.restaurant_id == restaurant_id)
    ).all()
    return set(rows)


def admin_user_ids(db: Session) -> set[int]:
    rows = db.scalars(select(User.id).where(User.role == UserRole.admin, User.is_active.is_(True))).all()
    return set(rows)


def follower_user_ids(db: Session, restaurant_id: int, menu_item_id: int | None = None) -> set[int]:
    uids = set(
        db.scalars(
            select(UserRestaurantFollow.user_id).where(UserRestaurantFollow.restaurant_id == restaurant_id)
        ).all()
    )
    if menu_item_id is not None:
        uids |= set(
            db.scalars(
                select(UserDishFollow.user_id).where(UserDishFollow.menu_item_id == menu_item_id)
            ).all()
        )
    return uids


def compute_submission_hash(customer_id: int, menu_item_id: int, category: str, summary: str) -> str:
    raw = f"{customer_id}:{menu_item_id}:{category}:{summary.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass
class PendingBroadcast:
    event: DomainEvent
    rooms: set[str]
    target_user_ids: set[int]
