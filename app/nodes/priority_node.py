"""
Priority / Risk Detection Node.

PDF: "rules, keywords, or lightweight logic to classify whether a case is
low, medium, or high priority. Example: issues involving suspicious
transactions, blocked accounts, or lost money may be marked as high priority."

Logic kết hợp 2 tín hiệu:
  1) Intent đã dự đoán (một số intent vốn dĩ rủi ro hơn).
  2) Từ khoá rủi ro xuất hiện trong tin nhắn của khách.
"""

from __future__ import annotations

import re
from typing import List

from app.core.schemas import IntentResult, Priority, PriorityResult


# Từ khoá đẩy mức ưu tiên lên cao
HIGH_RISK_KEYWORDS = [
    "fraud", "fraudulent", "stolen", "lost", "unauthorized", "unauthorised",
    "hacked", "scam", "suspicious", "blocked", "freeze", "frozen",
    "missing money", "didn't receive", "not received", "urgent", "asap",
    "immediately", "police",
]

MEDIUM_RISK_KEYWORDS = [
    "failed", "error", "stuck", "pending", "delay", "delayed", "wrong",
    "incorrect", "complaint",
]

# Một số intent rủi ro hơn theo ngữ cảnh (ngân hàng)
HIGH_RISK_INTENTS = {
    "balance_not_updated_after_bank_transfer",
    "balance_not_updated_after_cheque_or_cash_deposit",
    "cancel_transfer",
    "beneficiary_not_allowed",
}

MEDIUM_RISK_INTENTS = {
    "atm_support",
    "activate_my_card",
    "card_about_to_expire",
}


def _find_keywords(text: str, vocab: List[str]) -> List[str]:
    text_l = text.lower()
    found = []
    for kw in vocab:
        if re.search(r"\b" + re.escape(kw) + r"\b", text_l):
            found.append(kw)
    return found


class PriorityNode:
    def __call__(self, message: str, intent: IntentResult) -> PriorityResult:
        high_kw = _find_keywords(message, HIGH_RISK_KEYWORDS)
        med_kw = _find_keywords(message, MEDIUM_RISK_KEYWORDS)

        reasons: List[str] = []
        level: Priority = Priority.LOW

        if high_kw:
            level = Priority.HIGH
            reasons.append(f"high-risk keywords: {', '.join(high_kw)}")
        elif intent.intent in HIGH_RISK_INTENTS:
            level = Priority.HIGH
            reasons.append(f"intent '{intent.intent}' is high-risk by policy")
        elif med_kw or intent.intent in MEDIUM_RISK_INTENTS:
            level = Priority.MEDIUM
            if med_kw:
                reasons.append(f"medium-risk keywords: {', '.join(med_kw)}")
            if intent.intent in MEDIUM_RISK_INTENTS:
                reasons.append(f"intent '{intent.intent}' is medium-risk")
        else:
            reasons.append("no risk signals detected")

        # Confidence intent thấp cũng nên nâng mức theo dõi
        if intent.confidence < 0.5 and level == Priority.LOW:
            level = Priority.MEDIUM
            reasons.append("low intent confidence")

        return PriorityResult(
            level=level,
            reason="; ".join(reasons),
            matched_keywords=high_kw + med_kw,
        )
