"""AllergyGuard 3.0 REST API routes: Indian dictionary, dishes, hidden detector,
restaurant question assistant, product comparison, label learning, allergy passport,
history intelligence, community corrections, awareness cards, and admin management."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select

from app.api.deps import DB, CurrentAdmin, CurrentCustomer, CurrentUser
from app.core.observability import log_event
from app.models import (
    AllergenAwarenessCard,
    AllergyPassport,
    Assessment,
    CommunityCorrection,
    IndianDish,
    IndianIngredient,
    LearningProgress,
    PassportShareToken,
    ProductComparison,
    User,
)
from app.models.common import utcnow
from app.seed.learning_data import LEARNING_MODULES
from app.services.admin_audit import admin_audit
from app.services.indian_platform import (
    build_history_insights,
    create_passport_token,
    detect_hidden_ingredients,
    generate_restaurant_questions,
    hash_share_token,
    run_product_comparison,
)

router = APIRouter(tags=["allergyguard 3.0"])


# ---- 1. Indian Ingredient Dictionary ----


@router.get("/indian/ingredients")
def list_indian_ingredients(
    db: DB,
    q: str = "",
    category: str = "",
    region: str = "",
    allergen: str = "",
    letter: str = "",
) -> list[dict]:
    stmt = select(IndianIngredient).where(IndianIngredient.is_deleted == False)  # noqa: E712
    if category:
        stmt = stmt.where(IndianIngredient.category == category)
    rows = db.scalars(stmt.order_by(IndianIngredient.name_en)).all()
    ql = q.strip().lower()
    rl = region.strip().lower()
    al = allergen.strip().lower()
    ll = letter.strip().lower()
    out = []
    for r in rows:
        if ll and not r.name_en.lower().startswith(ll):
            continue
        if rl and not any(rl in reg.lower() for reg in (r.regional_usage or [])):
            continue
        if al and not any(al == link.get("allergen_code", "").lower() for link in (r.allergen_links or [])):
            continue
        if ql:
            haystack = " ".join([
                r.name_en, r.name_mr, r.name_hi, r.scientific_name, r.description_en,
                " ".join(r.alternate_names or []), " ".join(r.hidden_label_names or []),
            ]).lower()
            if ql not in haystack:
                continue
        out.append({
            "slug": r.slug,
            "name_en": r.name_en,
            "name_mr": r.name_mr,
            "name_hi": r.name_hi,
            "alternate_names": r.alternate_names,
            "scientific_name": r.scientific_name,
            "category": r.category,
            "regional_usage": r.regional_usage,
            "allergen_links": r.allergen_links,
            "verification_status": r.verification_status,
        })
    return out


@router.get("/indian/ingredients/{slug}")
def get_indian_ingredient(slug: str, db: DB) -> dict:
    r = db.scalar(select(IndianIngredient).where(IndianIngredient.slug == slug, IndianIngredient.is_deleted == False))  # noqa: E712
    if r is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ingredient not found.")
    # Find related dishes mentioning this ingredient
    dishes = db.scalars(select(IndianDish).where(IndianDish.is_deleted == False)).all()  # noqa: E712
    key_terms = {r.slug.replace("-", " "), r.name_en.split("(")[0].strip().lower()}
    related_dishes = []
    for d in dishes:
        flat = " ".join(sum((d.ingredients_breakdown or {}).values(), [])).lower()
        if any(t and t in flat for t in key_terms):
            related_dishes.append({"slug": d.slug, "name_en": d.name_en, "region": d.region})
    return {
        "slug": r.slug,
        "name_en": r.name_en,
        "name_mr": r.name_mr,
        "name_hi": r.name_hi,
        "alternate_names": r.alternate_names,
        "scientific_name": r.scientific_name,
        "category": r.category,
        "description_en": r.description_en,
        "description_mr": r.description_mr,
        "description_hi": r.description_hi,
        "culinary_uses": r.culinary_uses,
        "regional_usage": r.regional_usage,
        "typical_composition": r.typical_composition,
        "allergen_links": r.allergen_links,
        "hidden_label_names": r.hidden_label_names,
        "cross_contact_notes": r.cross_contact_notes,
        "sources": r.sources,
        "verification_status": r.verification_status,
        "last_reviewed_at": r.last_reviewed_at,
        "related_dishes": related_dishes[:10],
    }


# ---- 2. Hidden Ingredient Detector ----


class HiddenDetectIn(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    ocr: bool = False


@router.post("/indian/hidden-detector")
def hidden_detector(data: HiddenDetectIn, _: CurrentUser, db: DB) -> dict:
    return detect_hidden_ingredients(db, data.text, ocr=data.ocr)


# ---- 3 & 8. What's Inside This Dish & Regional Discovery ----


@router.get("/indian/regions")
def list_regions(db: DB) -> list[dict]:
    rows = db.scalars(select(IndianDish).where(IndianDish.is_deleted == False)).all()  # noqa: E712
    counts: dict[str, int] = {}
    for d in rows:
        counts[d.region] = counts.get(d.region, 0) + 1
    return [{"region": k, "dish_count": v} for k, v in sorted(counts.items())]


@router.get("/indian/dishes")
def list_indian_dishes(db: DB, q: str = "", region: str = "", allergen: str = "") -> list[dict]:
    stmt = select(IndianDish).where(IndianDish.is_deleted == False)  # noqa: E712
    if region:
        stmt = stmt.where(IndianDish.region == region)
    rows = db.scalars(stmt.order_by(IndianDish.name_en)).all()
    ql = q.strip().lower()
    al = allergen.strip().lower()
    out = []
    for d in rows:
        if al and not any(al == a.get("allergen_code", "").lower() for a in (d.potential_allergens or [])):
            continue
        if ql:
            hay = " ".join([d.name_en, d.name_mr, d.name_hi, d.region, d.cuisine, d.description_en]).lower()
            if ql not in hay:
                continue
        out.append({
            "slug": d.slug,
            "name_en": d.name_en,
            "name_mr": d.name_mr,
            "name_hi": d.name_hi,
            "region": d.region,
            "cuisine": d.cuisine,
            "description_en": d.description_en,
            "potential_allergens": d.potential_allergens,
            "verification_status": d.verification_status,
        })
    return out


@router.get("/indian/dishes/{slug}")
def get_indian_dish(slug: str, db: DB) -> dict:
    d = db.scalar(select(IndianDish).where(IndianDish.slug == slug, IndianDish.is_deleted == False))  # noqa: E712
    if d is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dish not found.")
    return {
        "slug": d.slug,
        "name_en": d.name_en,
        "name_mr": d.name_mr,
        "name_hi": d.name_hi,
        "region": d.region,
        "cuisine": d.cuisine,
        "description_en": d.description_en,
        "description_mr": d.description_mr,
        "description_hi": d.description_hi,
        "ingredients_breakdown": d.ingredients_breakdown,
        "variations": d.variations,
        "potential_allergens": d.potential_allergens,
        "hidden_allergen_notes": d.hidden_allergen_notes,
        "preparation_questions": d.preparation_questions,
        "sources": d.sources,
        "verification_status": d.verification_status,
        "last_reviewed_at": d.last_reviewed_at,
        "disclaimer": "Typical recipe reference only. A restaurant's actual ingredients and cross-contact practices may differ.",
    }


# ---- 4. Restaurant Question Assistant ----


class QuestionAssistIn(BaseModel):
    language: str = "en"
    dish_slug: str | None = None
    dish_name: str = ""
    extra_allergens: list[str] = Field(default_factory=list)


@router.post("/indian/restaurant-questions")
def restaurant_questions(data: QuestionAssistIn, user: CurrentCustomer, db: DB) -> dict:
    return generate_restaurant_questions(
        db,
        user,
        language=data.language,
        dish_slug=data.dish_slug,
        dish_name=data.dish_name,
        extra_allergens=data.extra_allergens,
    )


# ---- 5. Product Comparison ----


class CompareProductIn(BaseModel):
    label: str = ""
    brand: str = ""
    barcode: str = ""
    ingredients_text: str = ""
    may_contain_text: str = ""


class ComparisonCreateIn(BaseModel):
    title: str = Field(default="", max_length=200)
    products: list[CompareProductIn] = Field(min_length=2, max_length=4)
    allergen_codes: list[str] = Field(default_factory=list)
    save: bool = True


@router.post("/indian/comparisons")
def create_comparison(data: ComparisonCreateIn, user: CurrentCustomer, db: DB) -> dict:
    res = run_product_comparison(
        db,
        user,
        [p.model_dump() for p in data.products],
        allergen_codes=data.allergen_codes or None,
    )
    saved_id = None
    if data.save:
        title = data.title.strip() or " vs ".join(p["label"] for p in res["products"])[:180]
        rec = ProductComparison(user_id=user.id, title=title, items=res["products"])
        db.add(rec)
        db.commit()
        db.refresh(rec)
        saved_id = rec.id
    return {"id": saved_id, **res}


@router.get("/indian/comparisons")
def list_comparisons(user: CurrentCustomer, db: DB) -> list[dict]:
    rows = db.scalars(
        select(ProductComparison).where(ProductComparison.user_id == user.id).order_by(ProductComparison.created_at.desc())
    ).all()
    return [{"id": r.id, "title": r.title, "items": r.items, "created_at": r.created_at} for r in rows]


@router.delete("/indian/comparisons/{comparison_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comparison(comparison_id: int, user: CurrentCustomer, db: DB) -> None:
    rec = db.get(ProductComparison, comparison_id)
    if rec is None or rec.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Comparison not found.")
    db.delete(rec)
    db.commit()


# ---- 6. Food Label Learning Mode ----


@router.get("/indian/learning/modules")
def list_learning_modules(user: CurrentUser, db: DB) -> list[dict]:
    prog = {
        p.module_slug: p
        for p in db.scalars(select(LearningProgress).where(LearningProgress.user_id == user.id)).all()
    }
    return [
        {
            **m,
            "progress": {
                "completed": prog[m["slug"]].completed,
                "score": prog[m["slug"]].score,
                "total_questions": prog[m["slug"]].total_questions,
            }
            if m["slug"] in prog
            else {"completed": False, "score": 0, "total_questions": len(m["quiz"])},
        }
        for m in LEARNING_MODULES
    ]


class LearningProgressIn(BaseModel):
    module_slug: str
    answers: dict[str, int] = Field(default_factory=dict)


@router.post("/indian/learning/progress")
def save_learning_progress(data: LearningProgressIn, user: CurrentUser, db: DB) -> dict:
    mod = next((m for m in LEARNING_MODULES if m["slug"] == data.module_slug), None)
    if mod is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Learning module not found.")
    total = len(mod["quiz"])
    score = sum(1 for q in mod["quiz"] if data.answers.get(q["id"]) == q["correct_index"])
    rec = db.scalar(
        select(LearningProgress).where(
            LearningProgress.user_id == user.id,
            LearningProgress.module_slug == data.module_slug,
        )
    )
    if rec is None:
        rec = LearningProgress(user_id=user.id, module_slug=data.module_slug)
        db.add(rec)
    rec.completed = True
    rec.score = score
    rec.total_questions = total
    rec.answers = data.answers
    db.commit()
    return {"module_slug": rec.module_slug, "completed": rec.completed, "score": rec.score, "total_questions": rec.total_questions}


# ---- 7. Personal Allergy Passport ----


class PassportUpdateIn(BaseModel):
    preferred_language: str = "en"
    custom_notes: str = Field(default="", max_length=1000)
    emergency_contact: str = Field(default="", max_length=200)
    consent_given: bool = False


class ShareTokenIn(BaseModel):
    label: str = Field(default="Restaurant check", max_length=120)
    expires_hours: int = Field(default=24, ge=1, le=720)


def _passport_payload(db: Session, user: User, passport: AllergyPassport) -> dict:
    codes = [ca.allergen.code for ca in user.allergies]
    cards = {
        c.allergen_code: c
        for c in db.scalars(select(AllergenAwarenessCard).where(AllergenAwarenessCard.allergen_code.in_(codes))).all()
    } if codes else {}
    allergens = []
    for ca in user.allergies:
        c = cards.get(ca.allergen.code)
        allergens.append({
            "code": ca.allergen.code,
            "name_en": c.name_en if c else ca.allergen.name,
            "name_mr": c.name_mr if c else ca.allergen.name,
            "name_hi": c.name_hi if c else ca.allergen.name,
            "alternative_names": c.alternative_names if c else [],
        })
    return {
        "holder_name": user.full_name,
        "preferred_language": passport.preferred_language,
        "custom_notes": passport.custom_notes,
        "emergency_contact": passport.emergency_contact,
        "consent_given": passport.consent_given,
        "allergens": allergens,
        "custom_allergies": [c.term for c in user.custom_allergies],
        "updated_at": passport.updated_at,
    }


@router.get("/indian/passport")
def get_passport(user: CurrentCustomer, db: DB) -> dict:
    p = db.scalar(select(AllergyPassport).where(AllergyPassport.user_id == user.id))
    if p is None:
        p = AllergyPassport(user_id=user.id)
        db.add(p)
        db.commit()
        db.refresh(p)
    tokens = db.scalars(
        select(PassportShareToken).where(PassportShareToken.passport_id == p.id).order_by(PassportShareToken.created_at.desc())
    ).all()
    return {
        **_passport_payload(db, user, p),
        "share_tokens": [
            {
                "id": t.id,
                "label": t.label,
                "expires_at": t.expires_at,
                "revoked_at": t.revoked_at,
                "access_count": t.access_count,
                "active": t.revoked_at is None and t.expires_at > utcnow(),
            }
            for t in tokens
        ],
    }


@router.put("/indian/passport")
def update_passport(data: PassportUpdateIn, user: CurrentCustomer, db: DB) -> dict:
    p = db.scalar(select(AllergyPassport).where(AllergyPassport.user_id == user.id))
    if p is None:
        p = AllergyPassport(user_id=user.id)
        db.add(p)
    p.preferred_language = data.preferred_language if data.preferred_language in ("en", "mr", "hi") else "en"
    p.custom_notes = data.custom_notes.strip()
    p.emergency_contact = data.emergency_contact.strip()
    p.consent_given = data.consent_given
    db.commit()
    db.refresh(p)
    return _passport_payload(db, user, p)


@router.get("/indian/passport/pdf")
def download_passport_pdf(
    user: CurrentCustomer,
    db: DB,
    mode: str = Query(default="quick", pattern="^(quick|detailed)$"),
    lang: str = Query(default="", pattern="^(|en|mr|hi)$"),
) -> Response:
    from app.services.passport_pdf import build_passport_pdf

    p = db.scalar(select(AllergyPassport).where(AllergyPassport.user_id == user.id))
    if p is None:
        p = AllergyPassport(user_id=user.id, preferred_language="en")
        db.add(p)
        db.commit()
        db.refresh(p)
    payload = _passport_payload(db, user, p)
    chosen_lang = lang or payload["preferred_language"]
    pdf_bytes = build_passport_pdf(
        holder_name=payload["holder_name"],
        lang=chosen_lang,
        mode=mode,
        allergens=payload["allergens"],
        custom_allergies=payload["custom_allergies"],
        custom_notes=payload["custom_notes"],
        emergency_contact=payload["emergency_contact"],
        consent_given=payload["consent_given"],
    )
    fname = f"AllergyGuard-Passport-{mode}-{chosen_lang}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@router.post("/indian/passport/share", status_code=status.HTTP_201_CREATED)
def share_passport(data: ShareTokenIn, user: CurrentCustomer, db: DB) -> dict:
    p = db.scalar(select(AllergyPassport).where(AllergyPassport.user_id == user.id))
    if p is None or not p.consent_given:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Explicit consent must be enabled before creating a share link.")
    tok, raw = create_passport_token(db, p, data.label, data.expires_hours)
    log_event("passport.share_created", token_id=tok.id)
    return {"id": tok.id, "token": raw, "expires_at": tok.expires_at, "label": tok.label}


@router.delete("/indian/passport/share/{token_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_passport_share(token_id: int, user: CurrentCustomer, db: DB) -> None:
    p = db.scalar(select(AllergyPassport).where(AllergyPassport.user_id == user.id))
    tok = db.get(PassportShareToken, token_id)
    if p is None or tok is None or tok.passport_id != p.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Share link not found.")
    tok.revoked_at = utcnow()
    db.commit()
    log_event("passport.share_revoked", token_id=tok.id)


@router.get("/public/passport/{raw_token}")
def view_shared_passport(raw_token: str, db: DB) -> dict:
    tok = db.scalar(select(PassportShareToken).where(PassportShareToken.token_hash == hash_share_token(raw_token)))
    if tok is None or tok.revoked_at is not None or tok.expires_at <= utcnow():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This allergy passport link is invalid, expired, or revoked.")
    passport = db.get(AllergyPassport, tok.passport_id)
    if passport is None or not passport.consent_given:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Passport unavailable.")
    user = db.get(User, passport.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Passport unavailable.")
    tok.access_count += 1
    db.commit()
    log_event("passport.shared_view", token_id=tok.id)
    return _passport_payload(db, user, passport)


# ---- 9. Scan History Intelligence ----


@router.get("/indian/history-insights")
def history_insights(user: CurrentCustomer, db: DB) -> dict:
    return build_history_insights(db, user)


# ---- 10. Community Ingredient Corrections ----


class CorrectionCreateIn(BaseModel):
    target_type: str = Field(pattern="^(ingredient|dish|alias|translation|product)$")
    target_slug: str = Field(default="", max_length=120)
    correction_kind: str = Field(min_length=2, max_length=60)
    proposed_value: dict = Field(default_factory=dict)
    existing_value: dict = Field(default_factory=dict)
    evidence_url: str = Field(default="", max_length=500)
    note: str = Field(min_length=5, max_length=2000)


@router.post("/indian/corrections", status_code=status.HTTP_201_CREATED)
def submit_correction(data: CorrectionCreateIn, user: CurrentUser, db: DB) -> dict:
    dup = db.scalar(
        select(CommunityCorrection).where(
            CommunityCorrection.user_id == user.id,
            CommunityCorrection.target_type == data.target_type,
            CommunityCorrection.target_slug == data.target_slug,
            CommunityCorrection.status == "pending",
        )
    )
    if dup is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have a pending correction for this item.")
    rec = CommunityCorrection(
        user_id=user.id,
        target_type=data.target_type,
        target_slug=data.target_slug.strip(),
        correction_kind=data.correction_kind.strip(),
        proposed_value=data.proposed_value,
        existing_value=data.existing_value,
        evidence_url=data.evidence_url.strip(),
        note=data.note.strip(),
        status="pending",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "status": rec.status, "created_at": rec.created_at}


@router.get("/indian/corrections/mine")
def my_corrections(user: CurrentUser, db: DB) -> list[dict]:
    rows = db.scalars(
        select(CommunityCorrection).where(CommunityCorrection.user_id == user.id).order_by(CommunityCorrection.created_at.desc())
    ).all()
    return [
        {
            "id": r.id,
            "target_type": r.target_type,
            "target_slug": r.target_slug,
            "correction_kind": r.correction_kind,
            "note": r.note,
            "status": r.status,
            "reviewer_note": r.reviewer_note,
            "created_at": r.created_at,
        }
        for r in rows
    ]


# ---- 11. Allergen Awareness Cards & Unified Search ----


@router.get("/indian/awareness")
def list_awareness_cards(db: DB) -> list[dict]:
    rows = db.scalars(select(AllergenAwarenessCard).order_by(AllergenAwarenessCard.name_en)).all()
    return [
        {
            "allergen_code": c.allergen_code,
            "name_en": c.name_en,
            "name_mr": c.name_mr,
            "name_hi": c.name_hi,
            "alternative_names": c.alternative_names,
            "indian_food_examples": c.indian_food_examples,
            "packaged_examples": c.packaged_examples,
            "label_terminology": c.label_terminology,
            "hidden_sources": c.hidden_sources,
            "sources": c.sources,
            "verification_status": c.verification_status,
        }
        for c in rows
    ]


@router.get("/indian/search")
def unified_search(db: DB, q: str = Query(min_length=1, max_length=100)) -> dict:
    ql = q.strip().lower()
    ingredients = [
        {"slug": r.slug, "name_en": r.name_en, "name_mr": r.name_mr, "name_hi": r.name_hi, "category": r.category}
        for r in db.scalars(select(IndianIngredient).where(IndianIngredient.is_deleted == False)).all()  # noqa: E712
        if ql in " ".join([r.name_en, r.name_mr, r.name_hi, " ".join(r.alternate_names or [])]).lower()
    ][:8]
    dishes = [
        {"slug": d.slug, "name_en": d.name_en, "name_mr": d.name_mr, "name_hi": d.name_hi, "region": d.region}
        for d in db.scalars(select(IndianDish).where(IndianDish.is_deleted == False)).all()  # noqa: E712
        if ql in " ".join([d.name_en, d.name_mr, d.name_hi, d.region, d.cuisine]).lower()
    ][:8]
    awareness = [
        {"allergen_code": c.allergen_code, "name_en": c.name_en, "name_mr": c.name_mr, "name_hi": c.name_hi}
        for c in db.scalars(select(AllergenAwarenessCard)).all()
        if ql in " ".join([c.name_en, c.name_mr, c.name_hi, " ".join(c.alternative_names or [])]).lower()
    ][:6]
    learning = [
        {"slug": m["slug"], "title_en": m["title_en"], "title_mr": m["title_mr"], "title_hi": m["title_hi"]}
        for m in LEARNING_MODULES
        if ql in " ".join([m["title_en"], m["summary_en"]]).lower()
    ][:5]
    return {"ingredients": ingredients, "dishes": dishes, "awareness": awareness, "learning": learning}


# ---- Admin Knowledge & Correction Management ----


class AdminCorrectionDecisionIn(BaseModel):
    status: str = Field(pattern="^(approved|rejected|needs_info)$")
    reviewer_note: str = Field(default="", max_length=2000)


@router.get("/admin/indian/corrections")
def admin_list_corrections(_: CurrentAdmin, db: DB, status_filter: str = "") -> list[dict]:
    stmt = select(CommunityCorrection).order_by(CommunityCorrection.created_at.desc())
    if status_filter:
        stmt = stmt.where(CommunityCorrection.status == status_filter)
    rows = db.scalars(stmt).all()
    return [
        {
            "id": r.id,
            "target_type": r.target_type,
            "target_slug": r.target_slug,
            "correction_kind": r.correction_kind,
            "proposed_value": r.proposed_value,
            "existing_value": r.existing_value,
            "evidence_url": r.evidence_url,
            "note": r.note,
            "status": r.status,
            "reviewer_note": r.reviewer_note,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/admin/indian/corrections/{correction_id}/decision")
def admin_decide_correction(correction_id: int, data: AdminCorrectionDecisionIn, admin: CurrentAdmin, db: DB) -> dict:
    rec = db.get(CommunityCorrection, correction_id)
    if rec is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Correction not found.")
    rec.status = data.status
    rec.reviewer_id = admin.id
    rec.reviewer_note = data.reviewer_note.strip()
    rec.reviewed_at = utcnow()
    db.commit()
    admin_audit(db, admin, f"indian_correction.{data.status}", "community_correction", rec.id, {"target_type": rec.target_type, "target_slug": rec.target_slug})
    return {"id": rec.id, "status": rec.status, "reviewer_note": rec.reviewer_note}


class AdminIngredientIn(BaseModel):
    slug: str = Field(min_length=2, max_length=100)
    name_en: str = Field(min_length=2, max_length=200)
    name_mr: str = ""
    name_hi: str = ""
    category: str = "spices_masalas"
    description_en: str = ""
    alternate_names: list[str] = Field(default_factory=list)
    allergen_links: list[dict] = Field(default_factory=list)
    verification_status: str = "verified"


@router.post("/admin/indian/ingredients", status_code=status.HTTP_201_CREATED)
def admin_upsert_ingredient(data: AdminIngredientIn, admin: CurrentAdmin, db: DB) -> dict:
    rec = db.scalar(select(IndianIngredient).where(IndianIngredient.slug == data.slug))
    created = rec is None
    if rec is None:
        rec = IndianIngredient(slug=data.slug)
        db.add(rec)
    rec.name_en = data.name_en
    rec.name_mr = data.name_mr
    rec.name_hi = data.name_hi
    rec.category = data.category
    rec.description_en = data.description_en
    rec.alternate_names = data.alternate_names
    rec.allergen_links = data.allergen_links
    rec.verification_status = data.verification_status
    rec.last_reviewed_at = utcnow()
    db.commit()
    admin_audit(db, admin, "indian_ingredient.upsert", "indian_ingredient", rec.id, {"slug": rec.slug, "created": created})
    return {"slug": rec.slug, "verification_status": rec.verification_status}
