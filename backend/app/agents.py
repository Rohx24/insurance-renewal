"""The three domain agents.

Each agent is a pure function of the policy record. They are deliberately
rule-based (no LLM calls) so the prototype is deterministic, offline, and
easy to reason about in an interview. Each returns a structured verdict plus
the trace entry it contributes to the shared graph state.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Dict, Tuple

from .data import MARKET_RATES, MIN_NOTICE_DAYS

# Small artificial latency so the live SSE dashboard shows a visible
# "running" phase per agent. Purely cosmetic for the demo.
_AGENT_DELAY_SECONDS = 0.9


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _trace(agent: str, rating: str, reasoning: str) -> Dict[str, Any]:
    return {
        "agent": agent,
        "rating": rating,
        "reasoning": reasoning,
        "timestamp": _now_iso(),
    }


# ---------------------------------------------------------------------------
# History Agent
# ---------------------------------------------------------------------------
def assess_history(policy: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Read claims + payment history, output a risk trend.

    Trend is driven by the direction of the claims series and reinforced by
    the on-time payment ratio.
    """
    time.sleep(_AGENT_DELAY_SECONDS)

    claims = policy.get("claims", [])
    on_time = policy.get("on_time_ratio", 1.0)

    first, last = (claims[0], claims[-1]) if claims else (0, 0)
    if last < first * 0.75:
        trend = "improving"
    elif last > first * 1.25:
        trend = "worsening"
    else:
        trend = "stable"

    # A poor payment record pulls an otherwise stable holder toward worsening.
    if on_time < 0.8 and trend == "stable":
        trend = "worsening"

    total = sum(claims)
    reasoning = (
        f"Claims moved {first:,} -> {last:,} across {len(claims)} events "
        f"(total {total:,}); on-time payment ratio {on_time:.0%}. "
        f"Risk trend assessed as {trend}."
    )

    verdict = {"rating": trend, "reasoning": reasoning, "rule": None}
    return verdict, _trace("History Agent", trend, reasoning)


# ---------------------------------------------------------------------------
# Market Agent
# ---------------------------------------------------------------------------
def assess_market(policy: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Compare the current premium against the mock market-rate band."""
    time.sleep(_AGENT_DELAY_SECONDS)

    segment = policy.get("segment")
    premium = policy.get("current_premium", 0)
    band = MARKET_RATES.get(segment, {"low": premium, "high": premium})

    if premium < band["low"]:
        rating = "underpriced"
    elif premium > band["high"]:
        rating = "overpriced"
    else:
        rating = "fair"

    reasoning = (
        f"Current premium ${premium:,} vs. market band "
        f"${band['low']:,}-${band['high']:,} for segment '{segment}'. "
        f"Priced {rating}."
    )

    verdict = {"rating": rating, "reasoning": reasoning, "rule": None}
    return verdict, _trace("Market Agent", rating, reasoning)


# ---------------------------------------------------------------------------
# Compliance Agent
# ---------------------------------------------------------------------------
def assess_compliance(policy: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Check the renewal against a few hardcoded regulatory rules."""
    time.sleep(_AGENT_DELAY_SECONDS)

    notice = policy.get("notice_days_given", 0)
    denial = policy.get("denial", False)
    denial_reason = policy.get("denial_reason")

    rule: str | None = None
    rating = "pass"

    # Rule 1: minimum notice period must be met.
    if notice < MIN_NOTICE_DAYS:
        rating = "flag"
        rule = (
            f"Minimum notice period not met "
            f"({notice}d given, {MIN_NOTICE_DAYS}d required)"
        )
    # Rule 2: a denial must carry a documented reason.
    elif denial and not denial_reason:
        rating = "flag"
        rule = "Coverage denial without a documented reason"

    if rating == "pass":
        reasoning = (
            f"Notice period {notice}d (>= {MIN_NOTICE_DAYS}d) and no "
            f"undocumented denial. All regulatory checks pass."
        )
    else:
        reasoning = f"Regulatory rule triggered: {rule}."

    verdict = {"rating": rating, "reasoning": reasoning, "rule": rule}
    return verdict, _trace("Compliance Agent", rating, reasoning)
