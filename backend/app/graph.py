"""LangGraph orchestration for the renewal decision.

Graph shape (genuine graph, not a linear chain):

                    ┌──────────────┐
              ┌────>│ history_agent│────┐
              │     └──────────────┘    │
    START ────┤                         ├──> decision ──(conditional)──┐
              │     ┌──────────────┐    │                              │
              ├────>│ market_agent │────┤          ┌───────────────────┼──> auto_approve ──> END
              │     └──────────────┘    │          │                   │
              │     ┌──────────────┐    │          ├──> recommend_adjustment ──> END
              └────>│compliance_ag.│────┘          │                   │
                    └──────────────┘               └──> flag_for_human_review ──> END

* history / market / compliance run in PARALLEL (three edges out of START).
* They converge on ``decision`` (LangGraph waits for all three — a barrier).
* ``decision`` computes a recommendation, then a CONDITIONAL EDGE routes to
  exactly one of three terminal nodes.
"""

from __future__ import annotations

from typing import Any, Dict

from langgraph.graph import END, START, StateGraph

from .agents import assess_compliance, assess_history, assess_market
from .state import RenewalState

# Node names the SSE layer keys off of.
AGENT_NODES = ["history_agent", "market_agent", "compliance_agent"]
TERMINAL_NODES = ["auto_approve", "recommend_adjustment", "flag_for_human_review"]


# ---------------------------------------------------------------------------
# Agent nodes — each returns a partial state update.
# ---------------------------------------------------------------------------
def _history_node(state: RenewalState) -> Dict[str, Any]:
    verdict, trace = assess_history(state["policy"])
    return {"history": verdict, "trace": [trace]}


def _market_node(state: RenewalState) -> Dict[str, Any]:
    verdict, trace = assess_market(state["policy"])
    return {"market": verdict, "trace": [trace]}


def _compliance_node(state: RenewalState) -> Dict[str, Any]:
    verdict, trace = assess_compliance(state["policy"])
    return {"compliance": verdict, "trace": [trace]}


# ---------------------------------------------------------------------------
# Decision node — aggregates the three verdicts into a recommendation and a
# confidence score. The actual branch is chosen by ``route_decision`` below.
# ---------------------------------------------------------------------------
def _decision_node(state: RenewalState) -> Dict[str, Any]:
    history = state["history"]["rating"]
    market = state["market"]["rating"]
    compliance = state["compliance"]["rating"]

    if compliance == "flag":
        decision = "flag_for_human_review"
        reasoning = (
            "Compliance flagged the renewal — a human underwriter must review "
            "before any action."
        )
        confidence = 0.95
    elif history == "worsening":
        decision = "flag_for_human_review"
        reasoning = (
            "Risk trend is worsening; escalating to a human underwriter for a "
            "coverage/pricing decision."
        )
        confidence = 0.8
    elif market in ("underpriced", "overpriced"):
        decision = "recommend_adjustment"
        reasoning = (
            f"Premium is {market} versus market and risk is {history}; "
            f"recommend a premium adjustment at renewal."
        )
        confidence = 0.85 if history == "improving" else 0.75
    else:
        decision = "auto_approve"
        reasoning = (
            f"Risk is {history}, pricing is fair, and compliance passed — "
            f"safe to auto-approve the renewal."
        )
        confidence = 0.9 if history == "improving" else 0.82

    trace = {
        "agent": "Decision Node",
        "rating": decision,
        "reasoning": reasoning,
        "timestamp": _now_iso(),
    }
    return {
        "decision": decision,
        "decision_reasoning": reasoning,
        "confidence": confidence,
        "trace": [trace],
    }


def _now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# Conditional router — reads the decision the decision node computed and
# returns the name of the terminal node to route to. This is the genuine
# conditional edge that LangGraph resolves at runtime.
# ---------------------------------------------------------------------------
def route_decision(state: RenewalState) -> str:
    return state["decision"]


# ---------------------------------------------------------------------------
# Terminal nodes — finalize the run. Kept minimal; they exist so the branch is
# a real graph edge rather than an if/else in application code.
# ---------------------------------------------------------------------------
def _terminal_factory(label: str, message: str):
    def _node(state: RenewalState) -> Dict[str, Any]:
        return {
            "trace": [
                {
                    "agent": "Outcome",
                    "rating": label,
                    "reasoning": message,
                    "timestamp": _now_iso(),
                }
            ]
        }

    return _node


def build_graph():
    """Assemble and compile the renewal graph."""
    builder = StateGraph(RenewalState)

    builder.add_node("history_agent", _history_node)
    builder.add_node("market_agent", _market_node)
    builder.add_node("compliance_agent", _compliance_node)
    builder.add_node("decision_gate", _decision_node)

    builder.add_node(
        "auto_approve",
        _terminal_factory("auto_approve", "Renewal auto-approved with no changes."),
    )
    builder.add_node(
        "recommend_adjustment",
        _terminal_factory(
            "recommend_adjustment", "Renewal approved pending a premium adjustment."
        ),
    )
    builder.add_node(
        "flag_for_human_review",
        _terminal_factory(
            "flag_for_human_review", "Renewal routed to a human underwriter."
        ),
    )

    # Parallel fan-out: three independent agents off START.
    builder.add_edge(START, "history_agent")
    builder.add_edge(START, "market_agent")
    builder.add_edge(START, "compliance_agent")

    # Barrier join: decision waits for all three agents.
    builder.add_edge("history_agent", "decision_gate")
    builder.add_edge("market_agent", "decision_gate")
    builder.add_edge("compliance_agent", "decision_gate")

    # Conditional branch to exactly one terminal node.
    builder.add_conditional_edges(
        "decision_gate",
        route_decision,
        {
            "auto_approve": "auto_approve",
            "recommend_adjustment": "recommend_adjustment",
            "flag_for_human_review": "flag_for_human_review",
        },
    )

    for node in TERMINAL_NODES:
        builder.add_edge(node, END)

    return builder.compile()


# Compile once at import time; the graph is stateless across runs.
GRAPH = build_graph()
