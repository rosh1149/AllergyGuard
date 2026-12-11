"""Turn a finished AnalysisResult into a readable explanation.

The template is always available. If an OpenRouter API key is configured, OpenRouter rewrites the
explanation from the structured result only; its output is checked and discarded (falling back to
the template) if it drops one of the user's allergens or makes a safety claim.
"""

from __future__ import annotations

import json
import logging
import re

from app.core.llm import llm_service
from app.engine.types import AnalysisResult, Outcome

log = logging.getLogger(__name__)

_HEADLINES_BY_LANG: dict[str, dict[Outcome, str]] = {
    "en": {
        Outcome.PRESENT: "One or more of your allergens was found.",
        Outcome.POSSIBLE_CROSS_CONTACT: "There may be a cross-contact risk for one or more of your allergens.",
        Outcome.UNKNOWN: "There is not enough clear information to check all of your allergens.",
        Outcome.NOT_LISTED_IN_VERIFIED_RECORDS: (
            "None of your allergens were found in the verified records. "
            "This does not guarantee they are absent."
        ),
    },
    "mr": {
        Outcome.PRESENT: "तुमच्या ॲलर्जींपैकी एक किंवा अधिक घटक आढळले आहेत.",
        Outcome.POSSIBLE_CROSS_CONTACT: "तुमच्या ॲलर्जींपैकी एक किंवा अधिक घटकांचा क्रॉस-संपर्क (cross-contact) धोका असू शकतो.",
        Outcome.UNKNOWN: "तुमच्या सर्व ॲलर्जी तपासण्यासाठी पुरेशी स्पष्ट माहिती उपलब्ध नाही.",
        Outcome.NOT_LISTED_IN_VERIFIED_RECORDS: (
            "पडताळलेल्या नोंदींमध्ये तुमचे कोणतेही ॲलर्जी घटक आढळले नाहीत. "
            "ते पूर्णपणे अनुपस्थित आहेत याची ही खात्री नाही."
        ),
    },
    "hi": {
        Outcome.PRESENT: "आपके एक या अधिक एलर्जी कारक पाए गए हैं।",
        Outcome.POSSIBLE_CROSS_CONTACT: "आपके एक या अधिक एलर्जी कारकों के क्रॉस-संपर्क (cross-contact) का जोखिम हो सकता है।",
        Outcome.UNKNOWN: "आपकी सभी एलर्जी की जांच के लिए पर्याप्त स्पष्ट जानकारी उपलब्ध नहीं है।",
        Outcome.NOT_LISTED_IN_VERIFIED_RECORDS: (
            "सत्यापित रिकॉर्ड में आपका कोई भी एलर्जी कारक नहीं पाया गया। "
            "यह इस बात की गारंटी नहीं है कि वे पूरी तरह अनुपस्थित हैं।"
        ),
    },
}

_LABELS_BY_LANG = {
    "en": {
        "checked": "Checked",
        "your_allergens": "Your allergens",
        "other_allergens": "Other allergens found",
        "conflicts": "Conflicting information",
        "limitations": "Limitations",
    },
    "mr": {
        "checked": "तपासलेले",
        "your_allergens": "तुमचे ॲलर्जी घटक",
        "other_allergens": "इतर आढळलेले ॲलर्जी घटक",
        "conflicts": "परस्परविरोधी माहिती",
        "limitations": "मर्यादा",
    },
    "hi": {
        "checked": "जांचा गया",
        "your_allergens": "आपके एलर्जी कारक",
        "other_allergens": "अन्य पाए गए एलर्जी कारक",
        "conflicts": "परस्पर विरोधी जानकारी",
        "limitations": "सीमाएं",
    },
}

_OUTCOME_LABELS_BY_LANG: dict[str, dict[Outcome, str]] = {
    "mr": {
        Outcome.PRESENT: "उपस्थित",
        Outcome.POSSIBLE_CROSS_CONTACT: "संभाव्य क्रॉस-संपर्क",
        Outcome.UNKNOWN: "अज्ञात / अपुरी माहिती",
        Outcome.NOT_LISTED_IN_VERIFIED_RECORDS: "सत्यापित नोंदींमध्ये आढळले नाही",
    },
    "hi": {
        Outcome.PRESENT: "उपस्थित",
        Outcome.POSSIBLE_CROSS_CONTACT: "संभावित क्रॉस-संपर्क",
        Outcome.UNKNOWN: "अज्ञात / अपर्याप्त जानकारी",
        Outcome.NOT_LISTED_IN_VERIFIED_RECORDS: "सत्यापित रिकॉर्ड में सूचीबद्ध नहीं",
    },
}


def template_explanation(result: AnalysisResult, lang: str = "en") -> str:
    loc = lang if lang in _HEADLINES_BY_LANG else "en"
    headlines = _HEADLINES_BY_LANG[loc]
    labels = _LABELS_BY_LANG[loc]
    outcome_labels = _OUTCOME_LABELS_BY_LANG.get(loc)

    lines = [headlines[result.overall_outcome]]
    if result.identity_label:
        lines.append(f"{labels['checked']}: {result.identity_label}.")
    lines.append("")
    lines.append(f"{labels['your_allergens']}:")
    for a in result.your_allergens:
        o_label = outcome_labels[a.outcome] if outcome_labels else a.outcome_label
        reason = f" {a.reasons[0]}" if (loc == "en" and a.reasons) else ""
        lines.append(f"- {a.name}: {o_label}.{reason}".rstrip())
    if result.other_allergens:
        lines.append("")
        other_list = ", ".join(
            f"{a.name} ({(outcome_labels[a.outcome] if outcome_labels else a.outcome_label).lower()})"
            for a in result.other_allergens
        )
        lines.append(f"{labels['other_allergens']}: {other_list}.")
    if result.conflicts:
        lines.append("")
        lines.append(f"{labels['conflicts']}:")
        lines.extend(f"- {c.description}" for c in result.conflicts)
    if result.limitations:
        lines.append("")
        lines.append(f"{labels['limitations']}:")
        lines.extend(f"- {lim}" for lim in result.limitations)
    return "\n".join(lines)


_SYSTEM_PROMPT = """You explain food-allergen analysis results to a person with food allergies.

You receive a JSON analysis produced by a rule-based engine. Write a short, plain-language explanation (under 180 words) of what was found for the person's own allergens, the evidence behind each finding, and what remains uncertain.

Hard rules:
- Use only facts in the JSON. Do not add ingredients, allergens, sources or general knowledge about the food.
- Keep every outcome exactly as given. Mention each of the person's allergens by its name, with its outcome.
- "Not listed in verified records" means the allergen was not found in the records available. It is not proof of absence; say so.
- Never say or imply the food is safe, allergen-free, or fine to eat, and do not give medical advice.
- If there are conflicts or limitations, mention them.
- End by suggesting they confirm with the manufacturer or restaurant staff.
- Plain text only, no markdown headings."""

_FORBIDDEN = re.compile(
    r"\b(is|are|it's|looks|seems|should be|perfectly|completely|totally)\s+(safe|fine|ok|okay)\b"
    r"|\bsafe\s+(to|for)\s+(eat|consume|you)\b|\byou\s+can\s+(?:safely\s+)?(?:eat|enjoy|consume)\b"
    r"|\benjoy\s+(?:it|this|with\s+confidence)\b|\bnothing\s+to\s+worry\b|\bharmless\b"
    r"|\ballergen[\s-]free\b|\bno\s+risk\b|\bno\s+cross[\s-]contact(?:\s+risk)?\b"
    r"|(?<!not )\bproof\s+of\s+absence\b|\bproven\s+absent\b|\bcompletely\s+absent\b"
    r"|\bdefinitely\s+(?:absent|free|not\s+present)\b"
    r"|(?<!not a )(?<!no )(?<!does not )(?<!cannot )\bguarantee",
    re.I,
)


def _llm_payload(result: AnalysisResult) -> str:
    def brief(a):
        return {
            "allergen": a.name,
            "outcome": a.outcome_label,
            "reasons": a.reasons,
            "evidence": [
                {
                    "ingredient": e.ingredient,
                    "matched_as": e.matched_as or e.matched_term,
                    "match_method": e.match_method,
                    "concept": e.concept,
                    "foodon_id": e.foodon_id,
                    "relationship_path": e.relationship_path,
                    "certainty": e.certainty,
                    "source_name": e.source_name,
                    "needs_confirmation": e.needs_confirmation,
                }
                for e in a.evidence[:8]
            ],
        }

    foodon_refs = [
        {"ingredient": ing.original_text, "concept": ing.concept_name or ing.concept, "foodon_id": ing.foodon_id}
        for ing in result.ingredients
        if ing.foodon_id
    ][:12]

    return json.dumps(
        {
            "checked_item": result.identity_label or None,
            "overall_outcome": result.overall_label,
            "your_allergens": [brief(a) for a in result.your_allergens],
            "other_allergens_found": [brief(a) for a in result.other_allergens],
            "retrieved_kb_foodon_context": foodon_refs,
            "conflicts": [c.description for c in result.conflicts],
            "limitations": result.limitations,
            "sources": [{"name": s.name, "type": s.type_label} for s in result.sources],
        },
        indent=1,
    )


def _clause_matches_outcome(ctx: str, outcome: Outcome) -> bool:
    if outcome == Outcome.PRESENT:
        if re.search(r"\b(not listed|not found|unknown|absent)\b", ctx):
            return False
        return bool(re.search(r"(?<!\bnot )\b(present|found|contains|detected)\b", ctx))
    if outcome == Outcome.POSSIBLE_CROSS_CONTACT:
        if re.search(r"\b(confirmed present|no cross[\s-]contact|not listed in)\b", ctx):
            return False
        return bool(re.search(r"\b(cross[\s-]contact|may contain)\b", ctx))
    if outcome == Outcome.UNKNOWN:
        if re.search(r"\b(not listed in|confirmed|definitely)\b", ctx) or re.search(r"(?<!\bnot )\bpresent\b", ctx):
            return False
        return bool(re.search(r"\b(unknown|unclear|not enough|cannot|could not|unverified)\b", ctx))
    if outcome == Outcome.NOT_LISTED_IN_VERIFIED_RECORDS:
        if re.search(r"(?<!\bnot )\bpresent\b", ctx) or re.search(r"(?<!\bnot proof that it is )(?<!\bnot proof it is )\babsent\b", ctx):
            return False
        return bool(re.search(r"\b(not listed in(?: the)? verified records|not found in)\b", ctx))
    return True


def _acceptable(text: str, result: AnalysisResult) -> bool:
    if not text or _FORBIDDEN.search(text):
        return False
    lowered = text.lower()
    clauses = [c.strip() for c in re.split(r"(?<=[.!?;])\s+|\n+", lowered) if c.strip()]
    for a in result.your_allergens:
        name_re = re.compile(rf"\b{re.escape(a.name.lower())}\b")
        if not name_re.search(lowered):
            return False
        matching = [c for c in clauses if name_re.search(c)]
        if not matching or not _clause_matches_outcome(" ".join(matching), a.outcome):
            return False
    has_not_listed = any(a.outcome == Outcome.NOT_LISTED_IN_VERIFIED_RECORDS for a in result.your_allergens)
    if not has_not_listed and re.search(r"\bnot listed in(?: the)? verified records\b", lowered):
        return False
    return True


def llm_explanation(result: AnalysisResult, lang: str = "en") -> str | None:
    prompt = _SYSTEM_PROMPT
    if lang == "mr":
        prompt += "\n- Write the plain-language explanation in natural, medically accurate Marathi (मराठी)."
    elif lang == "hi":
        prompt += "\n- Write the plain-language explanation in natural, medically accurate Hindi (हिन्दी)."
    text = llm_service.generate_explanation(_llm_payload(result), prompt)
    if not text:
        return None
    if lang == "en" and not _acceptable(text, result):
        log.warning("LLM explanation rejected by output checks; using template")
        return None
    if _FORBIDDEN.search(text):
        log.warning("LLM explanation rejected by safety regex; using template")
        return None
    return text


def add_explanation(result: AnalysisResult, use_llm: bool = True, lang: str = "en") -> AnalysisResult:
    text = llm_explanation(result, lang=lang) if use_llm else None
    evidence_count = sum(len(a.evidence) for a in result.your_allergens)
    foodon_count = sum(1 for ing in result.ingredients if ing.foodon_id)
    needs_conf = any(ing.needs_confirmation for ing in result.ingredients)
    if text:
        result.explanation, result.explanation_source = text, "llm"
        mode = "openrouter_rag"
    else:
        result.explanation, result.explanation_source = template_explanation(result, lang=lang), "template"
        mode = "deterministic_template"
    result.explanation_grounding = {
        "mode": mode,
        "llm_available": bool(text),
        "evidence_items": evidence_count,
        "foodon_concepts": foodon_count,
        "manual_confirmation_needed": needs_conf,
        "language": lang if lang in _HEADLINES_BY_LANG else "en",
    }
    return result
