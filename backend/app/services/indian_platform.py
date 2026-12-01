"""Business logic for AllergyGuard 3.0 features (Indian knowledge, detector, questions,
comparisons, passport sharing, history intelligence, and community corrections)."""

from __future__ import annotations

import hashlib
import secrets
from collections import Counter
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engine.assess import assess, resolution_out
from app.engine.normalize import normalize_ingredients
from app.engine.service import get_knowledge_base, profile_for
from app.engine.types import AllergyProfile, AnalysisContext, EvidenceSource, Outcome, SourceType
from app.models import (
    Allergen,
    AllergenAwarenessCard,
    AllergyPassport,
    Assessment,
    CommunityCorrection,
    IndianDish,
    IndianIngredient,
    PassportShareToken,
    User,
)
from app.models.common import utcnow
from app.packaged.off import OFF_CACHE, OpenFoodFactsClient
from app.sources.open_food_facts import OpenFoodFactsAdapter

# Reviewed deterministic question templates per allergen in English, Marathi, and Hindi.
_QUESTION_BANK: dict[str, dict[str, list[str]]] = {
    "milk": {
        "en": [
            "Does this dish contain dairy butter, ghee, cream, paneer, khoya, or milk powder?",
            "Is the tawa, grill, or ladle shared with butter or paneer dishes?",
        ],
        "mr": [
            "या पदार्थामध्ये तूप, लोणी, क्रीम, पनीर, खवा किंवा दुधाची पावडर वापरली आहे का?",
            "तवा, ग्रिल किंवा पळी लोणी/पनीरच्या पदार्थांसोबतच वापरली जाते का?",
        ],
        "hi": [
            "क्या इस व्यंजन में घी, मक्खन, क्रीम, पनीर, खोया या मिल्क पाउडर का उपयोग हुआ है?",
            "क्या तवा, ग्रिल या करछी मक्खन या पनीर वाले व्यंजनों के साथ साझा की जाती है?",
        ],
    },
    "peanuts": {
        "en": [
            "Does the gravy, chutney, or garnish contain peanuts (groundnut / shengdana) or peanut oil?",
            "Are chutneys ground in the same mixer/wet grinder used for peanut chutney?",
        ],
        "mr": [
            "ग्रेव्ही, चटणी किंवा सजावटीमध्ये शेंगदाणे, दाण्याचा कूट किंवा शेंगदाण्याचे तेल वापरले आहे का?",
            "चटणी वाटण्यासाठी शेंगदाणा चटणीचेच मिक्सर/ग्राइंडर वापरले जाते का?",
        ],
        "hi": [
            "क्या ग्रेवी, चटनी या गार्निश में मूंगफली या मूंगफली का तेल इस्तेमाल किया गया है?",
            "क्या चटनी उसी मिक्सर/ग्राइंडर में पीसी जाती है जिसमें मूंगफली की चटनी बनती है?",
        ],
    },
    "tree_nuts": {
        "en": [
            "Is the gravy thickened with cashew paste (kaju), almond paste (badam), or nut-based cream?",
            "Are cashews, almonds, or pistachios used as garnish or in shared sweets prep?",
        ],
        "mr": [
            "ग्रेव्ही घट्ट करण्यासाठी काजू किंवा बदामाची पेस्ट वापरली आहे का?",
            "सजावटीसाठी काजू, बदाम किंवा पिस्ता वापरला आहे का?",
        ],
        "hi": [
            "क्या ग्रेवी को गाढ़ा करने के लिए काजू या बादाम का पेस्ट मिलाया गया है?",
            "क्या गार्निश में काजू, बादाम या पिस्ता का उपयोग किया गया है?",
        ],
    },
    "wheat": {
        "en": [
            "Does the recipe or spice mix use wheat flour (atta/maida), semolina (rava/suji), or compounded hing?",
            "Is the frying oil shared with wheat items such as samosas, puris, or bhaturas?",
        ],
        "mr": [
            "रेसिपीमध्ये किंवा मसाल्यात गव्हाचे पीठ, मैदा, रवा किंवा गव्हाचा हिंग वापरला आहे का?",
            "समोसा, पुरी किंवा भटुरे तळलेल्याच तेलात हा पदार्थ तळला जातो का?",
        ],
        "hi": [
            "क्या रेसिपी या मसाले में गेहूं का आटा, मैदा, सूजी या मिश्रित हींग का उपयोग हुआ है?",
            "क्या इसे उसी तेल में तला जाता है जिसमें समोसा, पूरी या भटूरे तले जाते हैं?",
        ],
    },
    "gluten": {
        "en": [
            "Does this dish or spice blend contain wheat, barley, semolina (rava), or compounded hing?",
            "Are shared fryers or tawas used for wheat flatbreads and snacks?",
        ],
        "mr": [
            "या पदार्थात किंवा मसाल्यात गहू, जव, रवा किंवा मिश्रित हिंग आहे का?",
            "चपाती, नान किंवा समोसे बनवलेल्याच तव्यावर/तेलात हा पदार्थ बनवला जातो का?",
        ],
        "hi": [
            "क्या इस व्यंजन या मसाले में गेहूं, जौ, सूजी या मिश्रित हींग शामिल है?",
            "क्या रोटी, नान या समोसे वाले तवे/तेल का ही उपयोग किया जाता है?",
        ],
    },
    "sesame": {
        "en": [
            "Are sesame seeds (til) or gingelly/sesame oil used in the tempering, chutney, or masala?",
            "Are breads or snacks prepared on trays that also hold sesame-topped items?",
        ],
        "mr": [
            "फोडणी, चटणी किंवा मसाल्यामध्ये तीळ किंवा तिळाचे तेल वापरले आहे का?",
            "तीळ लावलेले पदार्थ ठेवलेल्या ट्रेवरच हा पदार्थ तयार केला जातो का?",
        ],
        "hi": [
            "क्या तड़के, चटनी या मसाले में तिल या तिल का तेल इस्तेमाल किया गया है?",
            "क्या इसे तिल वाले उत्पादों के साथ साझा ट्रे या सतह पर तैयार किया जाता है?",
        ],
    },
    "mustard": {
        "en": [
            "Are mustard seeds (rai/mohri) or mustard oil (sarson) used in tempering or pickles?",
            "Are the same pans used for mustard-tempered dishes?",
        ],
        "mr": [
            "फोडणीमध्ये किंवा लोणच्यात मोहरी किंवा मोहरीचे तेल वापरले आहे का?",
            "मोहरीची फोडणी दिलेल्या भांड्यातच हा पदार्थ बनवला जातो का?",
        ],
        "hi": [
            "क्या तड़के या अचार में राई या सरसों का तेल उपयोग किया गया है?",
            "क्या सरसों के तड़के वाले बर्तन का ही उपयोग किया जाता है?",
        ],
    },
    "soy": {
        "en": [
            "Are soy sauce, tofu, soya chunks, or soy-based oils/sauces used in preparation?",
            "Are Indo-Chinese sauces prepared in shared woks?",
        ],
        "mr": [
            "तयारीमध्ये सोया सॉस, टोफू किंवा सोया वडी वापरली आहे का?",
            "इतर चायनीज सॉस बनवलेल्याच कढईत हा पदार्थ बनवला जातो का?",
        ],
        "hi": [
            "क्या इस व्यंजन में सोया सॉस, टोफू या सोया चंक्स का उपयोग हुआ है?",
            "क्या इसे अन्य सॉस वाली साझा कड़ाही में पकाया जाता है?",
        ],
    },
}

_GENERAL_QUESTIONS: dict[str, dict[str, list[str]]] = {
    "en": {
        "ingredient": [
            "Are pre-made packaged spice mixes, gravies, or sauces used in this dish?",
            "Has the kitchen changed any supplier or brand of cooking oil/masala recently?",
        ],
        "cross_contact": [
            "Can you inform the chef about my food allergy and use clean utensils and a clean pan?",
            "Is the same frying oil or wet grinder used for items containing my allergens?",
        ],
    },
    "mr": {
        "ingredient": [
            "या पदार्थात तयार पॅकेट मसाले, रेडी ग्रेव्ही किंवा सॉस वापरले आहेत का?",
            "अलीकडे मसाले किंवा तेलाचा ब्रँड बदलला आहे का?",
        ],
        "cross_contact": [
            "कृपया माझ्या अॅलर्जीबद्दल शेफना कळवून स्वच्छ भांडी आणि स्वतंत्र पॅन वापरता येईल का?",
            "माझ्या अॅलर्जीचे घटक असलेले पदार्थ तळलेलेच तेल किंवा मिक्सर वापरले जातात का?",
        ],
    },
    "hi": {
        "ingredient": [
            "क्या इस व्यंजन में पैकेट वाले तैयार मसाले, रेडी ग्रेवी या सॉस का उपयोग किया गया है?",
            "क्या हाल ही में मसालों या तेल का ब्रांड बदला गया है?",
        ],
        "cross_contact": [
            "क्या आप कृपया शेफ को मेरी एलर्जी के बारे में बताकर साफ बर्तन और अलग पैन उपयोग कर सकते हैं?",
            "क्या मेरी एलर्जी वाले खाद्य पदार्थों के साथ साझा तेल या ग्राइंडर का उपयोग होता है?",
        ],
    },
}


def detect_hidden_ingredients(db: Session, text: str, ocr: bool = False) -> dict:
    """Run existing engine normalization + KB mapping, enriched with Indian dictionary matches."""
    kb = get_knowledge_base(db)
    norm_items = normalize_ingredients(kb, text, ocr=ocr)
    resolutions = [resolution_out(kb, "input", n).model_dump() for n in norm_items]

    all_indian = db.scalars(select(IndianIngredient).where(IndianIngredient.is_deleted == False)).all()  # noqa: E712
    lowered = text.lower()
    indian_matches = []
    for ing in all_indian:
        terms = [ing.name_en.lower(), ing.name_mr.lower(), ing.name_hi.lower(), ing.slug] + [
            a.lower() for a in (ing.alternate_names or []) + (ing.hidden_label_names or [])
        ]
        matched_term = next((t for t in terms if t and t in lowered), None)
        if matched_term:
            indian_matches.append({
                "slug": ing.slug,
                "name_en": ing.name_en,
                "name_mr": ing.name_mr,
                "name_hi": ing.name_hi,
                "matched_term": matched_term,
                "allergen_links": ing.allergen_links,
                "verification_status": ing.verification_status,
                "cross_contact_notes": ing.cross_contact_notes,
            })

    return {
        "knowledge_version": kb.version,
        "items": resolutions,
        "indian_matches": indian_matches,
    }


def generate_restaurant_questions(
    db: Session,
    user: User,
    *,
    language: str = "en",
    dish_slug: str | None = None,
    dish_name: str = "",
    extra_allergens: list[str] | None = None,
) -> dict:
    lang = language if language in ("en", "mr", "hi") else "en"
    profile = profile_for(user)
    codes = sorted(profile.allergen_codes | set(extra_allergens or []))

    dish_obj = None
    if dish_slug:
        dish_obj = db.scalar(
            select(IndianDish).where(IndianDish.slug == dish_slug, IndianDish.is_deleted == False)  # noqa: E712
        )

    ingredient_qs: list[dict] = []
    cross_contact_qs: list[dict] = []

    if dish_obj:
        for q in dish_obj.preparation_questions or []:
            ingredient_qs.append({"allergen": "dish_specific", "question": q})
        for pa in dish_obj.potential_allergens or []:
            code = pa.get("allergen_code", "")
            if code and code not in codes and code in profile.allergen_codes:
                codes.append(code)

    for code in codes:
        bank = _QUESTION_BANK.get(code)
        if bank:
            qs = bank.get(lang, bank["en"])
            ingredient_qs.append({"allergen": code, "question": qs[0]})
            if len(qs) > 1:
                cross_contact_qs.append({"allergen": code, "question": qs[1]})
        else:
            if lang == "mr":
                ingredient_qs.append({"allergen": code, "question": f"या पदार्थात {code} किंवा त्याचे कोणतेही घटक वापरले आहेत का?"})
            elif lang == "hi":
                ingredient_qs.append({"allergen": code, "question": f"क्या इस व्यंजन में {code} या उससे बना कोई घटक शामिल है?"})
            else:
                ingredient_qs.append({"allergen": code, "question": f"Does this dish contain {code} or any ingredient derived from it?"})

    for q in _GENERAL_QUESTIONS[lang]["ingredient"]:
        ingredient_qs.append({"allergen": "general", "question": q})
    for q in _GENERAL_QUESTIONS[lang]["cross_contact"]:
        cross_contact_qs.append({"allergen": "general", "question": q})

    disclaimer = {
        "en": "These questions are generated to help you ask restaurant staff directly. AllergyGuard has not contacted the restaurant or verified its kitchen practices.",
        "mr": "हे प्रश्न तुम्हाला हॉटेल कर्मचाऱ्यांना थेट विचारण्यासाठी आहेत. AllergyGuard ने हॉटेलशी संपर्क साधलेला नाही किंवा स्वयंपाकघराची तपासणी केलेली नाही.",
        "hi": "ये प्रश्न आपको रेस्तरां स्टाफ से सीधे पूछने में सहायता के लिए हैं। AllergyGuard ने रेस्तरां से संपर्क नहीं किया है और न ही उनकी रसोई की पुष्टि की है।",
    }[lang]

    return {
        "language": lang,
        "dish_name": (dish_obj.name_en if dish_obj else dish_name) or "",
        "allergens_considered": codes,
        "ingredient_questions": ingredient_qs,
        "cross_contact_questions": cross_contact_qs,
        "disclaimer": disclaimer,
    }


def run_product_comparison(db: Session, user: User, products: list[dict], allergen_codes: list[str] | None = None) -> dict:
    """Assess 2-4 products using the real deterministic engine and highlight differences."""
    kb = get_knowledge_base(db)
    base_profile = profile_for(user)
    selected = AllergyProfile(
        allergen_codes=set(allergen_codes) if allergen_codes else base_profile.allergen_codes,
        custom_terms=base_profile.custom_terms,
    )
    off_adapter = OpenFoodFactsAdapter(OpenFoodFactsClient(cache=OFF_CACHE))
    evaluated = []

    for idx, p in enumerate(products[:4]):
        label = (p.get("label") or "").strip()
        barcode = (p.get("barcode") or "").strip()
        ingredients_text = (p.get("ingredients_text") or "").strip()
        may_contain = (p.get("may_contain_text") or "").strip()
        sources: list[EvidenceSource] = []
        brand = (p.get("brand") or "").strip()
        as_of = None

        if barcode:
            r = off_adapter.lookup(barcode)
            if r.ok and r.sources:
                sources.extend(r.sources)
                if r.payload:
                    label = label or r.payload.display_name
                    brand = brand or r.payload.brand
        if ingredients_text:
            sources.append(
                EvidenceSource(
                    id=f"cmp_{idx}",
                    type=SourceType.label_manual,
                    name=label or f"Product {idx + 1}",
                    reference="comparison input",
                    verification="label",
                    ingredients_text=ingredients_text,
                    cross_contact_text=may_contain,
                    complete=True,
                    confidence=1.0,
                )
            )
        ctx = AnalysisContext(identity_label=label or f"Product {idx + 1}", identity_confidence=0.95 if barcode else None)
        result = assess(kb, sources, selected, ctx)
        ing_names = [i.text for i in result.ingredients if i.text]
        evaluated.append({
            "label": label or f"Product {idx + 1}",
            "brand": brand,
            "barcode": barcode,
            "ingredients": ing_names,
            "unresolved": [i.original_text for i in result.ingredients if i.status == "unresolved"],
            "overall_outcome": result.overall_outcome.value,
            "overall_label": result.overall_label,
            "your_allergens": [
                {
                    "code": a.code,
                    "name": a.name,
                    "outcome": a.outcome.value,
                    "outcome_label": a.outcome_label,
                    "reasons": a.reasons,
                }
                for a in result.your_allergens
            ],
            "sources": [{"name": s.name, "type": s.type_label, "as_of": s.as_of.isoformat() if s.as_of else None} for s in result.sources],
            "limitations": result.limitations,
        })

    all_ing_sets = [set(item["ingredients"]) for item in evaluated]
    common = sorted(set.intersection(*all_ing_sets)) if len(all_ing_sets) >= 2 else []
    for item in evaluated:
        item["unique_ingredients"] = sorted(set(item["ingredients"]) - set(common))

    return {
        "knowledge_version": kb.version,
        "products": evaluated,
        "common_ingredients": common,
        "note": "Comparison uses the AllergyGuard deterministic engine. Missing data never implies safety.",
    }


def hash_share_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_passport_token(db: Session, passport: AllergyPassport, label: str, hours: int) -> tuple[PassportShareToken, str]:
    raw = secrets.token_urlsafe(24)
    tok = PassportShareToken(
        passport_id=passport.id,
        token_hash=hash_share_token(raw),
        label=label.strip()[:120],
        expires_at=utcnow() + timedelta(hours=max(1, min(hours, 24 * 30))),
    )
    db.add(tok)
    db.commit()
    db.refresh(tok)
    return tok, raw


def build_history_insights(db: Session, user: User) -> dict:
    rows = db.scalars(
        select(Assessment).where(Assessment.customer_id == user.id).order_by(Assessment.created_at.desc())
    ).all()
    by_outcome = Counter(r.overall_outcome for r in rows)
    by_kind = Counter(r.kind for r in rows)
    allergen_hits: Counter[str] = Counter()
    product_counts: Counter[str] = Counter()
    restaurant_counts: Counter[str] = Counter()
    unknown_count = 0

    for r in rows:
        if r.overall_outcome == Outcome.UNKNOWN.value:
            unknown_count += 1
        for code, out in (r.outcomes or {}).items():
            if out in (Outcome.PRESENT.value, Outcome.POSSIBLE_CROSS_CONTACT.value):
                allergen_hits[code] += 1
        if r.kind == "packaged" and r.label:
            product_counts[r.label] += 1
        elif r.kind == "restaurant" and r.label:
            restaurant_counts[r.label] += 1

    repeated_products = [
        {"label": lbl, "scans": cnt}
        for lbl, cnt in product_counts.most_common(10)
        if cnt > 1
    ]

    return {
        "total_checks": len(rows),
        "by_outcome": dict(by_outcome),
        "by_kind": dict(by_kind),
        "unknown_checks": unknown_count,
        "frequent_allergens": [{"code": c, "count": n} for c, n in allergen_hits.most_common(10)],
        "most_scanned_products": [{"label": l, "count": n} for l, n in product_counts.most_common(5)],
        "recent_restaurants": [{"label": l, "count": n} for l, n in restaurant_counts.most_common(5)],
        "repeated_products": repeated_products,
    }
