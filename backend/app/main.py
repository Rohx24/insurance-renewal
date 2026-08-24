"""FastAPI application: REST + Server-Sent Events for the renewal graph.

Endpoints
---------
GET  /policies                     -> list of mock policies for the selector
GET  /renewal/policy/{policy_id}   -> full detail for one policy
POST /renewal/evaluate             -> run the graph synchronously, return result
GET  /renewal/stream/{policy_id}   -> SSE: live per-agent status + final result
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from .data import get_policy, list_policies
from .graph import AGENT_NODES, GRAPH, TERMINAL_NODES

app = FastAPI(title="Policy Renewal Advisor", version="1.0.0")

# Permissive CORS so the Vite dev server (or any host) can reach the API
# directly; in Docker the frontend also proxies /api through nginx.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Human-friendly labels + the state key each agent node writes.
NODE_META = {
    "history_agent": {"label": "History Agent", "key": "history"},
    "market_agent": {"label": "Market Agent", "key": "market"},
    "compliance_agent": {"label": "Compliance Agent", "key": "compliance"},
}


class EvaluateRequest(BaseModel):
    policy_id: str


def _initial_state(policy: Dict[str, Any]) -> Dict[str, Any]:
    return {"policy_id": policy["policy_id"], "policy": policy, "trace": []}


def _result_payload(final_state: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "policy_id": final_state.get("policy_id"),
        "decision": final_state.get("decision"),
        "confidence": final_state.get("confidence"),
        "reasoning": final_state.get("decision_reasoning"),
        "verdicts": {
            "history": final_state.get("history"),
            "market": final_state.get("market"),
            "compliance": final_state.get("compliance"),
        },
        "trace": final_state.get("trace", []),
    }


# ---------------------------------------------------------------------------
# REST endpoints
# ---------------------------------------------------------------------------
@app.get("/")
def root() -> Dict[str, str]:
    return {"service": "Policy Renewal Advisor", "status": "ok"}


@app.get("/policies")
def policies() -> list[Dict[str, Any]]:
    return list_policies()


@app.get("/renewal/policy/{policy_id}")
def policy_detail(policy_id: str) -> Dict[str, Any]:
    policy = get_policy(policy_id)
    if policy is None:
        raise HTTPException(status_code=404, detail="policy not found")
    return policy


@app.post("/renewal/evaluate")
async def evaluate(req: EvaluateRequest) -> Dict[str, Any]:
    """Run the graph to completion and return the final decision + trace."""
    policy = get_policy(req.policy_id)
    if policy is None:
        raise HTTPException(status_code=404, detail="policy not found")
    final_state = await GRAPH.ainvoke(_initial_state(policy))
    return _result_payload(final_state)


# ---------------------------------------------------------------------------
# SSE endpoint — streams each agent through queued -> running -> complete,
# then the final decision. Progress is driven by LangGraph's own event stream
# (astream_events), so the UI reflects real node execution, not a fake timer.
# ---------------------------------------------------------------------------
@app.get("/renewal/stream/{policy_id}")
async def stream(policy_id: str):
    policy = get_policy(policy_id)
    if policy is None:
        raise HTTPException(status_code=404, detail="policy not found")

    async def event_gen():
        # 1) Announce the run and mark every agent queued.
        yield {
            "event": "run_start",
            "data": json.dumps(
                {
                    "policy_id": policy_id,
                    "holder": policy["holder"],
                    "agents": [NODE_META[n]["label"] for n in AGENT_NODES],
                }
            ),
        }
        for node in AGENT_NODES:
            yield {
                "event": "agent_status",
                "data": json.dumps(
                    {"agent": NODE_META[node]["label"], "node": node, "status": "queued"}
                ),
            }
            await asyncio.sleep(0.05)

        # Accumulate everything from this single streamed run so we never
        # execute the graph twice.
        collected: Dict[str, Any] = {
            "policy_id": policy_id,
            "trace": [],
            "verdicts": {"history": None, "market": None, "compliance": None},
        }

        def _absorb_trace(output: Dict[str, Any]) -> None:
            for entry in output.get("trace", []) or []:
                collected["trace"].append(entry)

        # astream_events emits each node at more than one nesting level, so
        # guard every node's start/end to fire exactly once.
        started: set[str] = set()
        ended: set[str] = set()

        # 2) Stream real node lifecycle events from LangGraph.
        async for ev in GRAPH.astream_events(_initial_state(policy), version="v2"):
            name = ev.get("name")
            node = name if name in NODE_META else ev.get("metadata", {}).get(
                "langgraph_node"
            )
            etype = ev.get("event")
            output = ev.get("data", {}).get("output") or {}

            if etype == "on_chain_start" and node in started:
                continue
            if etype == "on_chain_end" and node in ended:
                continue
            if etype == "on_chain_start":
                started.add(node)
            elif etype == "on_chain_end":
                ended.add(node)

            if node in NODE_META:
                if etype == "on_chain_start":
                    yield {
                        "event": "agent_status",
                        "data": json.dumps(
                            {
                                "agent": NODE_META[node]["label"],
                                "node": node,
                                "status": "running",
                            }
                        ),
                    }
                elif etype == "on_chain_end":
                    verdict = output.get(NODE_META[node]["key"])
                    collected["verdicts"][NODE_META[node]["key"]] = verdict
                    _absorb_trace(output)
                    yield {
                        "event": "agent_status",
                        "data": json.dumps(
                            {
                                "agent": NODE_META[node]["label"],
                                "node": node,
                                "status": "complete",
                                "verdict": verdict,
                            }
                        ),
                    }

            elif node == "decision_gate" and etype == "on_chain_end":
                collected["decision"] = output.get("decision")
                collected["confidence"] = output.get("confidence")
                collected["reasoning"] = output.get("decision_reasoning")
                _absorb_trace(output)
                yield {"event": "decision", "data": json.dumps({"status": "complete"})}

            elif node in TERMINAL_NODES and etype == "on_chain_end":
                _absorb_trace(output)

        # 3) Emit the final aggregated result, then close.
        yield {"event": "result", "data": json.dumps(collected)}
        yield {"event": "done", "data": json.dumps({"ok": True})}

    return EventSourceResponse(event_gen())
