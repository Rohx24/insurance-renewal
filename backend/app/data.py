"""Mock data store for the Policy Renewal Advisor.

Everything here is seeded, in-memory mock data — no real APIs or external
services. Five policyholders are crafted so that different runs exercise
every terminal branch of the decision graph (auto-approve, adjustment,
human review).
"""

from __future__ import annotations

from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Market rate reference table.
# For each policy "segment" we store the fair annual premium band that the
# Market Agent compares the current premium against.
# ---------------------------------------------------------------------------
MARKET_RATES: Dict[str, Dict[str, float]] = {
    "auto_standard": {"low": 900, "high": 1200},
    "auto_highrisk": {"low": 1600, "high": 2100},
    "home_standard": {"low": 1100, "high": 1500},
    "home_coastal": {"low": 2200, "high": 2900},
    "commercial_fleet": {"low": 5200, "high": 6800},
}

# Regulatory constant used by the Compliance Agent.
MIN_NOTICE_DAYS = 30

# ---------------------------------------------------------------------------
# Seed policyholders.
#
#   claims        : list of prior claim amounts, oldest -> newest
#   on_time_ratio : share of premium payments made on time (0..1)
#   current_premium / segment : feed the Market Agent
#   notice_days_given / denial / denial_reason : feed the Compliance Agent
# ---------------------------------------------------------------------------
POLICIES: List[Dict[str, Any]] = [
    {
        "policy_id": "POL-1001",
        "holder": "Amelia Chen",
        "product": "Auto — Comprehensive",
        "segment": "auto_standard",
        "current_premium": 1050,
        "claims": [2400, 1200, 300],          # shrinking -> improving
        "on_time_ratio": 0.98,
        "notice_days_given": 45,
        "denial": False,
        "denial_reason": None,
    },
    {
        "policy_id": "POL-1002",
        "holder": "Marcus Boone",
        "product": "Home — Standard",
        "segment": "home_standard",
        "current_premium": 980,               # below fair band -> underpriced
        "claims": [800, 850, 820],            # flat -> stable
        "on_time_ratio": 0.95,
        "notice_days_given": 38,
        "denial": False,
        "denial_reason": None,
    },
    {
        "policy_id": "POL-1003",
        "holder": "Priya Nadar",
        "product": "Home — Coastal",
        "segment": "home_coastal",
        "current_premium": 2500,
        "claims": [1200, 3100, 6400],         # growing -> worsening
        "on_time_ratio": 0.72,
        "notice_days_given": 40,
        "denial": False,
        "denial_reason": None,
    },
    {
        "policy_id": "POL-1004",
        "holder": "Devon Wright",
        "product": "Auto — High Risk",
        "segment": "auto_highrisk",
        "current_premium": 1850,
        "claims": [1500, 1400],               # stable
        "on_time_ratio": 0.90,
        "notice_days_given": 12,              # < 30 -> compliance flag
        "denial": True,
        "denial_reason": None,                # denial without reason -> flag
    },
    {
        "policy_id": "POL-1005",
        "holder": "Sofia Realename",
        "product": "Commercial — Fleet",
        "segment": "commercial_fleet",
        "current_premium": 7400,              # above fair band -> overpriced
        "claims": [4200, 3600, 2100],         # shrinking -> improving
        "on_time_ratio": 0.99,
        "notice_days_given": 60,
        "denial": False,
        "denial_reason": None,
    },
]

_POLICY_INDEX = {p["policy_id"]: p for p in POLICIES}


def list_policies() -> List[Dict[str, Any]]:
    """Return a compact list of policies for the selector UI."""
    return [
        {
            "policy_id": p["policy_id"],
            "holder": p["holder"],
            "product": p["product"],
            "current_premium": p["current_premium"],
        }
        for p in POLICIES
    ]


def get_policy(policy_id: str) -> Dict[str, Any] | None:
    """Look up a full policy record by id."""
    return _POLICY_INDEX.get(policy_id)
