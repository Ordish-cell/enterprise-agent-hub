from dataclasses import dataclass, field
from typing import Any
from app.core.permissions import RequestUser


@dataclass
class AgentState:
    prompt: str
    user: RequestUser
    intent: dict[str, Any] = field(default_factory=dict)
    plan: list[dict[str, Any]] = field(default_factory=list)
    retrieval_results: list[dict[str, Any]] = field(default_factory=list)
    tool_results: dict[str, Any] = field(default_factory=dict)
    output: dict[str, Any] = field(default_factory=dict)
    review: dict[str, Any] = field(default_factory=dict)
