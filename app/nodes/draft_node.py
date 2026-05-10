"""
Response Drafting Node.

PDF: "may call Ollama to generate a draft reply ... encouraged to use gpt-oss
in Ollama ... should take into account the customer message, the detected
intent, the priority level, and the retrieved policy. The output may include
the draft reply, missing information, and the next suggested action."

Yêu cầu model trả về JSON có 3 trường để parse cấu trúc.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.clients.base import BaseLLMClient
from app.clients.ollama_client import OllamaClient
from app.core.schemas import (
    DraftResult,
    IntentResult,
    PolicyResult,
    PriorityResult,
)

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are a senior customer support agent for a retail bank.
Write polite, concise replies in English (under 150 words).
Always ground your answer in the provided POLICY snippet — do not invent
new policies, fees, or numbers.
If the customer's message lacks key information needed to resolve the case
(account number, transaction reference, date, amount, recipient name, etc.),
list those items in `missing_information`.
Suggest the next concrete action in `suggested_action`.
Return ONLY a JSON object with these exact keys:
  - "draft_reply": string
  - "missing_information": array of strings
  - "suggested_action": string
"""


def build_user_prompt(
    message: str,
    intent: IntentResult,
    priority: PriorityResult,
    policy: PolicyResult,
) -> str:
    return f"""CUSTOMER MESSAGE:
{message}

DETECTED INTENT: {intent.intent} (confidence={intent.confidence:.2f})
PRIORITY: {priority.level.value} ({priority.reason})

POLICY (use this as the source of truth):
Title: {policy.title}
Snippet: {policy.snippet}

Now produce the JSON object as instructed."""


class DraftNode:
    def __init__(self, llm: Optional[BaseLLMClient] = None) -> None:
        self.llm = llm or OllamaClient()

    def __call__(
        self,
        message: str,
        intent: IntentResult,
        priority: PriorityResult,
        policy: PolicyResult,
    ) -> DraftResult:
        prompt = build_user_prompt(message, intent, priority, policy)

        try:
            data = self.llm.generate_json(
                prompt=prompt,
                system=SYSTEM_PROMPT,
                temperature=0.2,
                max_tokens=512,
            )
        except Exception as e:
            logger.exception("Draft generation failed: %s", e)
            return DraftResult(
                draft_reply=(
                    "We have received your request and our support team will "
                    "follow up shortly."
                ),
                missing_information=[],
                suggested_action="escalate_to_human",
            )

        # Bảo vệ: nếu model trả raw, dùng làm draft luôn
        if "_raw" in data:
            return DraftResult(
                draft_reply=data["_raw"][:1000],
                missing_information=[],
                suggested_action="review_manually",
            )

        return DraftResult(
            draft_reply=str(data.get("draft_reply", "")).strip(),
            missing_information=[
                str(x) for x in (data.get("missing_information") or [])
            ],
            suggested_action=(
                str(data["suggested_action"]).strip()
                if data.get("suggested_action")
                else None
            ),
        )
