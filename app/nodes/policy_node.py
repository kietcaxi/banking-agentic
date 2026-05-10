"""
Policy Retrieval Node.

PDF: "Given the predicted intent, this node returns the relevant policy or
guideline from policies.py. The purpose of this node is to ground the final
response in predefined support knowledge."
"""

from __future__ import annotations

from app.core.schemas import IntentResult, PolicyResult
from app.data.policies import get_policy, POLICIES


class PolicyNode:
    def __call__(self, intent: IntentResult) -> PolicyResult:
        policy = get_policy(intent.intent)
        found = intent.intent in POLICIES
        return PolicyResult(
            intent=intent.intent,
            title=policy["title"],
            snippet=policy["snippet"],
            found=found,
        )
