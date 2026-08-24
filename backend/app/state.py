"""Shared graph state and typed structures for the renewal graph.

The state is what flows between LangGraph nodes. Each agent node writes its
own verdict key plus one entry onto the shared ``trace`` list — that trace is
the explainability trail surfaced in the UI.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Dict, List, Optional, TypedDict


class AgentVerdict(TypedDict):
    """A single agent's structured output."""

    rating: str                 # e.g. "improving" / "fair" / "pass"
    reasoning: str              # short human-readable explanation
    rule: Optional[str]         # compliance rule triggered, if any


class TraceEntry(TypedDict):
    """One row of the explainability trail."""

    agent: str
    rating: str
    reasoning: str
    timestamp: str


class RenewalState(TypedDict, total=False):
    """The graph's shared state.

    ``trace`` uses ``operator.add`` as its reducer so that parallel nodes can
    each append their entry without clobbering one another.
    """

    policy_id: str
    policy: Dict[str, Any]

    history: AgentVerdict
    market: AgentVerdict
    compliance: AgentVerdict

    trace: Annotated[List[TraceEntry], operator.add]

    decision: str               # auto_approve | recommend_adjustment | flag_for_human_review
    decision_reasoning: str
    confidence: float
