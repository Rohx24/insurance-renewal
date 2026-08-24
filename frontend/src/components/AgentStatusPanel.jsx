import { STATUS_META, ratingClass } from "./labels";

function StatusPill({ status }) {
  const meta = STATUS_META[status] || STATUS_META.idle;
  return (
    <span className={`inline-flex items-center gap-1.5 text-xs ${meta.text}`}>
      <span className="relative flex h-2 w-2">
        {status === "running" && (
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-amber-400/60" />
        )}
        <span className={`relative inline-flex h-2 w-2 rounded-full ${meta.dot}`} />
      </span>
      {meta.label}
    </span>
  );
}

function AgentRow({ name, description, status, verdict }) {
  return (
    <div
      className={[
        "rounded-xl border p-4 transition-colors",
        status === "running"
          ? "border-amber-500/40 bg-amber-500/[0.04]"
          : status === "complete"
          ? "border-slate-700 bg-slate-900/50"
          : "border-slate-800 bg-slate-900/30",
      ].join(" ")}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="text-sm font-medium text-slate-100">{name}</div>
          <div className="text-xs text-slate-500">{description}</div>
        </div>
        <StatusPill status={status} />
      </div>

      {verdict && (
        <div className="mt-3 animate-fade-up">
          <span
            className={`inline-flex rounded-md px-2 py-0.5 text-xs font-medium ring-1 ${ratingClass(
              verdict.rating
            )}`}
          >
            {verdict.rating}
          </span>
          <p className="mt-2 text-xs leading-relaxed text-slate-400">
            {verdict.reasoning}
          </p>
        </div>
      )}
    </div>
  );
}

const AGENTS = [
  {
    key: "History Agent",
    description: "Claims + payment history → risk trend",
  },
  {
    key: "Market Agent",
    description: "Premium vs. market rate band → pricing",
  },
  {
    key: "Compliance Agent",
    description: "Regulatory rule checks → pass / flag",
  },
];

export default function AgentStatusPanel({ agentState, decisionDone }) {
  return (
    <div>
      <div className="mb-3 flex items-center gap-2">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
          Agent Pipeline
        </h2>
        <span className="text-xs text-slate-600">
          history + market + compliance run in parallel
        </span>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        {AGENTS.map((a) => {
          const s = agentState[a.key] || {};
          return (
            <AgentRow
              key={a.key}
              name={a.key}
              description={a.description}
              status={s.status || "idle"}
              verdict={s.verdict}
            />
          );
        })}
      </div>

      {/* Convergence indicator */}
      <div className="mt-3 flex items-center gap-3">
        <div className="h-px flex-1 bg-gradient-to-r from-transparent via-slate-700 to-slate-700" />
        <div
          className={[
            "rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors",
            decisionDone
              ? "border-indigo-500/50 bg-indigo-500/10 text-indigo-300"
              : "border-slate-800 bg-slate-900/40 text-slate-500",
          ].join(" ")}
        >
          Decision Node
        </div>
        <div className="h-px flex-1 bg-gradient-to-l from-transparent via-slate-700 to-slate-700" />
      </div>
    </div>
  );
}
