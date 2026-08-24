import { useEffect, useRef, useState } from "react";
import { fetchPolicies, streamRenewal } from "./api";
import PolicyCard from "./components/PolicyCard";
import AgentStatusPanel from "./components/AgentStatusPanel";
import ResultPanel from "./components/ResultPanel";

export default function App() {
  const [policies, setPolicies] = useState([]);
  const [selected, setSelected] = useState(null);
  const [running, setRunning] = useState(false);
  const [agentState, setAgentState] = useState({});
  const [decisionDone, setDecisionDone] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const esRef = useRef(null);

  useEffect(() => {
    fetchPolicies()
      .then((p) => {
        setPolicies(p);
        if (p.length) setSelected(p[0].policy_id);
      })
      .catch(() => setError("Could not reach the backend API."));
    return () => esRef.current && esRef.current.close();
  }, []);

  const run = () => {
    if (!selected || running) return;
    setRunning(true);
    setResult(null);
    setError(null);
    setDecisionDone(false);
    setAgentState({});

    esRef.current = streamRenewal(selected, {
      onAgentStatus: (d) =>
        setAgentState((prev) => ({
          ...prev,
          [d.agent]: { status: d.status, verdict: d.verdict || prev[d.agent]?.verdict },
        })),
      onDecision: () => setDecisionDone(true),
      onResult: (d) => setResult(d),
      onDone: () => setRunning(false),
      onError: () => {
        setRunning(false);
        setError("Stream interrupted. Is the backend running?");
      },
    });
  };

  const selectedPolicy = policies.find((p) => p.policy_id === selected);

  return (
    <div className="min-h-full">
      {/* Header */}
      <header className="border-b border-slate-800/80 bg-slate-950/60 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-500/15 ring-1 ring-indigo-500/30">
              <span className="text-indigo-300">◈</span>
            </div>
            <div>
              <h1 className="text-sm font-semibold text-slate-100">
                Policy Renewal Advisor
              </h1>
              <p className="text-xs text-slate-500">
                Multi-agent renewal decisioning · LangGraph orchestration
              </p>
            </div>
          </div>
          <span className="hidden rounded-full border border-slate-800 px-3 py-1 text-xs text-slate-400 sm:inline">
            Prototype · mock data
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-8">
        <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
          {/* Left: policy selector */}
          <section>
            <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-400">
              Policies
            </h2>
            <div className="space-y-2">
              {policies.map((p) => (
                <PolicyCard
                  key={p.policy_id}
                  policy={p}
                  selected={p.policy_id === selected}
                  disabled={running}
                  onSelect={setSelected}
                />
              ))}
              {!policies.length && !error && (
                <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-4 text-sm text-slate-500">
                  Loading policies…
                </div>
              )}
            </div>

            <button
              onClick={run}
              disabled={!selected || running}
              className={[
                "mt-4 w-full rounded-xl px-4 py-2.5 text-sm font-semibold transition-all",
                running
                  ? "cursor-not-allowed bg-slate-800 text-slate-500"
                  : "bg-indigo-500 text-white hover:bg-indigo-400 active:scale-[0.99]",
              ].join(" ")}
            >
              {running ? "Analyzing…" : "Run Renewal Analysis"}
            </button>

            {error && (
              <p className="mt-3 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                {error}
              </p>
            )}
          </section>

          {/* Right: pipeline + result */}
          <section className="space-y-6">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-5">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <div className="text-sm font-medium text-slate-100">
                    {selectedPolicy ? selectedPolicy.holder : "No policy selected"}
                  </div>
                  <div className="text-xs text-slate-500">
                    {selectedPolicy
                      ? `${selectedPolicy.product} · ${selectedPolicy.policy_id}`
                      : "Choose a policy to begin"}
                  </div>
                </div>
                {selectedPolicy && (
                  <div className="text-right">
                    <div className="text-xs text-slate-500">Current premium</div>
                    <div className="text-sm font-semibold text-slate-200">
                      ${selectedPolicy.current_premium.toLocaleString()}
                    </div>
                  </div>
                )}
              </div>

              <AgentStatusPanel
                agentState={agentState}
                decisionDone={decisionDone}
              />
            </div>

            {result ? (
              <ResultPanel result={result} />
            ) : (
              <div className="rounded-2xl border border-dashed border-slate-800 bg-slate-900/20 p-8 text-center text-sm text-slate-500">
                Run an analysis to see the recommendation and the full agent
                trace here.
              </div>
            )}
          </section>
        </div>

        <footer className="mt-10 text-center text-xs text-slate-600">
          FastAPI · LangGraph · SSE · React + Vite + Tailwind
        </footer>
      </main>
    </div>
  );
}
