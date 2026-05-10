"""
Schemas dùng chung trong cả pipeline.

PDF yêu cầu:
- request schema, response schema
- node outputs (intent, priority, policy, draft, validation, routing)
- trace format
"""

from __future__ import annotations

from enum import Enum
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field


# ---------- Enums ----------
class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RouteDecision(str, Enum):
    SEND_REPLY = "send_reply"
    ASK_FOR_INFO = "ask_for_info"
    ESCALATE = "escalate"


# ---------- Request / Response của API ----------
class CustomerRequest(BaseModel):
    message: str = Field(..., description="Tin nhắn của khách hàng")
    customer_id: Optional[str] = Field(default=None, description="ID khách hàng (tuỳ chọn)")


class NodeTrace(BaseModel):
    """Một bước trong pipeline, để debug/quan sát."""
    node: str
    output: Dict[str, Any]
    elapsed_ms: float


class AgentResponse(BaseModel):
    """Kết quả cuối cùng trả về cho client."""
    decision: RouteDecision
    final_message: str
    intent: "IntentResult"
    priority: "PriorityResult"
    policy: "PolicyResult"
    draft: "DraftResult"
    validation: "ValidationResult"
    trace: List[NodeTrace] = Field(default_factory=list)


# ---------- Output của từng node ----------
class IntentResult(BaseModel):
    intent: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    raw_output: Optional[str] = None


class PriorityResult(BaseModel):
    level: Priority
    reason: str
    matched_keywords: List[str] = Field(default_factory=list)


class PolicyResult(BaseModel):
    intent: str
    title: str
    snippet: str
    found: bool = True


class DraftResult(BaseModel):
    draft_reply: str
    missing_information: List[str] = Field(default_factory=list)
    suggested_action: Optional[str] = None


class ValidationResult(BaseModel):
    is_valid: bool
    issues: List[str] = Field(default_factory=list)
    confidence_ok: bool = True
    length_ok: bool = True
    grounded_in_policy: bool = True


class RouterResult(BaseModel):
    decision: RouteDecision
    reason: str
    final_message: str


# Cho phép forward refs (AgentResponse tham chiếu các class bên dưới)
AgentResponse.model_rebuild()
