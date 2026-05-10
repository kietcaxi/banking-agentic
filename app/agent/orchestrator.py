"""
Orchestrator: gọi 6 node theo đúng thứ tự PDF yêu cầu và gom trace.
"""

from __future__ import annotations

import time
from typing import Optional

from app.core.schemas import (
    AgentResponse,
    NodeTrace,
)
from app.nodes.intent_node import IntentNode
from app.nodes.priority_node import PriorityNode
from app.nodes.policy_node import PolicyNode
from app.nodes.draft_node import DraftNode
from app.nodes.validation_node import ValidationNode
from app.nodes.router_node import RouterNode


class BankingAgent:
    def __init__(
        self,
        intent_node: Optional[IntentNode] = None,
        priority_node: Optional[PriorityNode] = None,
        policy_node: Optional[PolicyNode] = None,
        draft_node: Optional[DraftNode] = None,
        validation_node: Optional[ValidationNode] = None,
        router_node: Optional[RouterNode] = None,
    ) -> None:
        self.intent_node = intent_node or IntentNode()
        self.priority_node = priority_node or PriorityNode()
        self.policy_node = policy_node or PolicyNode()
        self.draft_node = draft_node or DraftNode()
        self.validation_node = validation_node or ValidationNode()
        self.router_node = router_node or RouterNode()

    def run(self, message: str) -> AgentResponse:
        trace = []

        # 1. Intent
        t0 = time.perf_counter()
        intent = self.intent_node(message)
        trace.append(
            NodeTrace(
                node="intent",
                output=intent.model_dump(),
                elapsed_ms=(time.perf_counter() - t0) * 1000,
            )
        )

        # 2. Priority
        t0 = time.perf_counter()
        priority = self.priority_node(message, intent)
        trace.append(
            NodeTrace(
                node="priority",
                output=priority.model_dump(),
                elapsed_ms=(time.perf_counter() - t0) * 1000,
            )
        )

        # 3. Policy
        t0 = time.perf_counter()
        policy = self.policy_node(intent)
        trace.append(
            NodeTrace(
                node="policy",
                output=policy.model_dump(),
                elapsed_ms=(time.perf_counter() - t0) * 1000,
            )
        )

        # 4. Draft (LLM)
        t0 = time.perf_counter()
        draft = self.draft_node(message, intent, priority, policy)
        trace.append(
            NodeTrace(
                node="draft",
                output=draft.model_dump(),
                elapsed_ms=(time.perf_counter() - t0) * 1000,
            )
        )

        # 5. Validation
        t0 = time.perf_counter()
        validation = self.validation_node(draft, intent, policy)
        trace.append(
            NodeTrace(
                node="validation",
                output=validation.model_dump(),
                elapsed_ms=(time.perf_counter() - t0) * 1000,
            )
        )

        # 6. Router
        t0 = time.perf_counter()
        router = self.router_node(intent, priority, draft, validation)
        trace.append(
            NodeTrace(
                node="router",
                output=router.model_dump(),
                elapsed_ms=(time.perf_counter() - t0) * 1000,
            )
        )

        return AgentResponse(
            decision=router.decision,
            final_message=router.final_message,
            intent=intent,
            priority=priority,
            policy=policy,
            draft=draft,
            validation=validation,
            trace=trace,
        )
