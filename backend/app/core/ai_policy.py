"""Centralized AI escalation policy and structured decision diagnostics."""

from __future__ import annotations

import enum
import time
from typing import Any

from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.llm import llm_service


class AiReasonCode(str, enum.Enum):
    SUFFICIENT_LABEL_EVIDENCE = "SUFFICIENT_LABEL_EVIDENCE"
    OCR_CONFIDENCE_BELOW_THRESHOLD = "OCR_CONFIDENCE_BELOW_THRESHOLD"
    INGREDIENT_HEADING_MISSING = "INGREDIENT_HEADING_MISSING"
    LABEL_INCOMPLETE = "LABEL_INCOMPLETE"
    OCR_CORRUPTION_DETECTED = "OCR_CORRUPTION_DETECTED"
    PRODUCT_IDENTITY_UNRESOLVED = "PRODUCT_IDENTITY_UNRESOLVED"
    PRODUCT_VARIANT_AMBIGUOUS = "PRODUCT_VARIANT_AMBIGUOUS"
    LOCAL_VISION_SELECTED = "LOCAL_VISION_SELECTED"
    LOCAL_VISION_RESOLVED_TASK = "LOCAL_VISION_RESOLVED_TASK"
    LOCAL_VISION_UNAVAILABLE = "LOCAL_VISION_UNAVAILABLE"
    LOCAL_VISION_UNSUITABLE = "LOCAL_VISION_UNSUITABLE"
    OPENROUTER_SELECTED = "OPENROUTER_SELECTED"
    OPENROUTER_UNAVAILABLE = "OPENROUTER_UNAVAILABLE"
    AI_BUDGET_EXHAUSTED = "AI_BUDGET_EXHAUSTED"
    AI_RATE_LIMIT_REACHED = "AI_RATE_LIMIT_REACHED"
    ASSESSMENT_DEADLINE_REACHED = "ASSESSMENT_DEADLINE_REACHED"
    EXTERNAL_PROCESSING_NOT_PERMITTED = "EXTERNAL_PROCESSING_NOT_PERMITTED"
    MIXED_PRODUCTS_REJECTED = "MIXED_PRODUCTS_REJECTED"
    UNCERTAINTY_NOT_RESOLVABLE_BY_AI = "UNCERTAINTY_NOT_RESOLVABLE_BY_AI"
    NO_MEANINGFUL_AI_BENEFIT = "NO_MEANINGFUL_AI_BENEFIT"
    AI_OUTPUT_VALIDATION_FAILED = "AI_OUTPUT_VALIDATION_FAILED"
    DETERMINISTIC_FALLBACK_USED = "DETERMINISTIC_FALLBACK_USED"


class AiDecisionDiagnostic(BaseModel):
    correlation_id: str = ""
    task: str
    triggered: bool
    reason_code: AiReasonCode
    ocr_confidence: float | None = None
    heading_found: bool | None = None
    label_complete: bool | None = None
    identity_state: str = ""
    selected_provider: str = "none"
    selected_model: str = ""
    provider_available: bool = False
    remaining_daily_budget: int | None = None
    duration_ms: int = 0
    validation_status: str = "not_applicable"  # passed | failed | skipped | not_applicable
    fallback_reason: str = ""
    contributed_evidence: bool = False
    extra: dict[str, Any] = Field(default_factory=dict)


def remaining_openrouter_daily_budget() -> int:
    """Return remaining free-tier daily OpenRouter requests without consuming quota."""
    s = get_settings()
    daily_limit = max(1, s.openrouter_daily_limit)
    today = time.strftime("%Y-%m-%d", time.gmtime())

    from app.core.redis_state import get_redis, redis_key

    r = get_redis()
    if r is not None:
        try:
            used = int(r.get(redis_key(f"or_daily:{today}")) or 0)
            return max(0, daily_limit - used)
        except Exception:
            pass

    with llm_service._lock:
        if getattr(llm_service, "_daily_date", "") == today:
            used = int(getattr(llm_service, "_daily_count", 0))
            return max(0, daily_limit - used)
    return daily_limit


def evaluate_ocr_ai_need(
    *,
    ingredients_text: str,
    ocr_confidence: float,
    found_heading: bool,
    cropped_or_incomplete: bool,
    mixed_products: bool = False,
    external_permitted: bool = True,
) -> tuple[bool, AiReasonCode]:
    """Decide whether remote OCR interpretation is justified by evidence state."""
    if mixed_products:
        return False, AiReasonCode.MIXED_PRODUCTS_REJECTED
    if not external_permitted:
        return False, AiReasonCode.EXTERNAL_PROCESSING_NOT_PERMITTED
    if not ingredients_text.strip():
        return False, AiReasonCode.UNCERTAINTY_NOT_RESOLVABLE_BY_AI

    s = get_settings()
    needs_help = False
    trigger_reason = AiReasonCode.SUFFICIENT_LABEL_EVIDENCE
    if not found_heading:
        needs_help = True
        trigger_reason = AiReasonCode.INGREDIENT_HEADING_MISSING
    elif cropped_or_incomplete:
        needs_help = True
        trigger_reason = AiReasonCode.LABEL_INCOMPLETE
    elif ocr_confidence < s.ocr_ai_confidence_threshold:
        needs_help = True
        trigger_reason = AiReasonCode.OCR_CONFIDENCE_BELOW_THRESHOLD

    if not needs_help:
        return False, AiReasonCode.SUFFICIENT_LABEL_EVIDENCE
    if remaining_openrouter_daily_budget() <= 0:
        return False, AiReasonCode.AI_BUDGET_EXHAUSTED
    if not llm_service.is_available():
        return False, AiReasonCode.OPENROUTER_UNAVAILABLE
    return True, trigger_reason


def evaluate_explanation_ai_need(*, allow_llm_explanation: bool = False) -> tuple[bool, AiReasonCode]:
    """Use fast deterministic templates by default unless AI explanation is explicitly requested."""
    if not allow_llm_explanation:
        return False, AiReasonCode.DETERMINISTIC_FALLBACK_USED
    if remaining_openrouter_daily_budget() <= 0:
        return False, AiReasonCode.AI_BUDGET_EXHAUSTED
    if not llm_service.is_available():
        return False, AiReasonCode.OPENROUTER_UNAVAILABLE
    return True, AiReasonCode.OPENROUTER_SELECTED
