// Single relative base URL. In dev, Vite proxies /api -> :8000; in Docker,
// nginx proxies /api -> the backend service. No hardcoded hosts.
const BASE = import.meta.env.VITE_API_BASE || "/api";

export async function fetchPolicies() {
  const res = await fetch(`${BASE}/policies`);
  if (!res.ok) throw new Error("failed to load policies");
  return res.json();
}

// Open the SSE stream for a policy and wire up handlers. The stream endpoint
// runs the LangGraph graph and is the source of truth for the live UI; the
// separate POST /renewal/evaluate exists for non-streaming API clients.
// Returns the EventSource so the caller can close it.
export function streamRenewal(policyId, handlers) {
  const es = new EventSource(`${BASE}/renewal/stream/${policyId}`);

  const on = (name, fn) =>
    es.addEventListener(name, (e) => fn(JSON.parse(e.data)));

  on("run_start", handlers.onRunStart || (() => {}));
  on("agent_status", handlers.onAgentStatus || (() => {}));
  on("decision", handlers.onDecision || (() => {}));
  on("result", handlers.onResult || (() => {}));
  on("done", () => {
    es.close();
    (handlers.onDone || (() => {}))();
  });
  es.onerror = () => {
    es.close();
    (handlers.onError || (() => {}))();
  };

  return es;
}
