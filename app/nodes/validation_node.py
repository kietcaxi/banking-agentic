"""
Validation Node.

PDF: "may verify whether the response is too short, whether important
information is missing, or whether the detected intent confidence is too low.
... should help improve reliability and transparency."
"""

from __future__ import annotations

from typing import List

from app.core.schemas import (
    DraftResult,
    IntentResult,
    PolicyResult,
    ValidationResult,
)
from app.core.settings import settings


def _looks_grounded(draft: str, policy_snippet: str) -> bool:
    """Heuristic đơn giản: chia nhỏ policy thành cụm 4 từ và kiểm tra
    draft có chia sẻ ít nhất một cụm với policy không (tránh hallucination)."""
    if not draft or not policy_snippet:
        return False
    words = policy_snippet.lower().split()
    grams = [" ".join(words[i : i + 4]) for i in range(0, len(words) - 3)]
    draft_l = draft.lower()
    for g in grams:
        if g in draft_l:
            return True
    return False


class ValidationNode:
    def __call__(
        self,
        draft: DraftResult,
        intent: IntentResult,
        policy: PolicyResult,
    ) -> ValidationResult:
        issues: List[str] = []

        # 1) Confidence intent
        confidence_ok = intent.confidence >= settings.intent_confidence_threshold
        if not confidence_ok:
            issues.append(
                f"intent confidence too low ({intent.confidence:.2f} < "
                f"{settings.intent_confidence_threshold})"
            )

        # 2) Độ dài draft
        length_ok = len(draft.draft_reply.strip()) >= settings.min_response_length
        if not length_ok:
            issues.append("draft reply too short")

        # 3) Có grounding trong policy
        grounded = _looks_grounded(draft.draft_reply, policy.snippet)
        if not grounded:
            issues.append("draft does not appear to reference the policy snippet")

        # 4) Có thông tin còn thiếu
        if draft.missing_information:
            issues.append(
                "missing information from customer: "
                + ", ".join(draft.missing_information)
            )

        # 5) Policy không tìm thấy
        if not policy.found:
            issues.append("no specific policy found for this intent")

        is_valid = confidence_ok and length_ok and grounded and policy.found

        return ValidationResult(
            is_valid=is_valid,
            issues=issues,
            confidence_ok=confidence_ok,
            length_ok=length_ok,
            grounded_in_policy=grounded,
        )
