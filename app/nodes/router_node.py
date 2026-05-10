"""
Router (Escalation) Node.

PDF: "decides whether the system should:
  - Send a reply directly.
  - Ask the customer for more information.
  - Or escalate the case to a human support team.
The routing decision should be based on the outputs of the previous nodes."
"""

from __future__ import annotations

from app.core.schemas import (
    DraftResult,
    IntentResult,
    Priority,
    PriorityResult,
    RouteDecision,
    RouterResult,
    ValidationResult,
)


class RouterNode:
    def __call__(
        self,
        intent: IntentResult,
        priority: PriorityResult,
        draft: DraftResult,
        validation: ValidationResult,
    ) -> RouterResult:
        # 1) Ưu tiên cao → escalate ngay
        if priority.level == Priority.HIGH:
            return RouterResult(
                decision=RouteDecision.ESCALATE,
                reason=f"high-priority case ({priority.reason})",
                final_message=(
                    "Your case has been flagged as high priority and has been "
                    "transferred to our human support team. They will contact "
                    "you shortly."
                ),
            )

        # 2) Validation fail nghiêm trọng → escalate
        if not validation.is_valid and (
            not validation.confidence_ok or not validation.grounded_in_policy
        ):
            return RouterResult(
                decision=RouteDecision.ESCALATE,
                reason="validation failed: " + "; ".join(validation.issues),
                final_message=(
                    "We are connecting you to a human support agent who can "
                    "assist you further."
                ),
            )

        # 3) Thiếu thông tin từ KH → hỏi thêm
        if draft.missing_information:
            ask = (
                "Could you please provide the following details so we can "
                "help you better: "
                + "; ".join(draft.missing_information)
                + "?"
            )
            return RouterResult(
                decision=RouteDecision.ASK_FOR_INFO,
                reason="customer information incomplete",
                final_message=draft.draft_reply + "\n\n" + ask,
            )

        # 4) Mọi thứ ok → gửi draft
        return RouterResult(
            decision=RouteDecision.SEND_REPLY,
            reason="all checks passed",
            final_message=draft.draft_reply,
        )
