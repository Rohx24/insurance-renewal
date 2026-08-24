import { useState } from "react";
import { DECISION_META, ratingClass } from "./labels";

function ConfidenceBar({ value }) {
  const pct = Math.round((value || 0) * 100);
  const color =
    pct >= 85 ? "bg-emerald-400" : pct >= 75 ? "bg-amber-400" : "bg-rose-400";
  return (
    <div>
      <div className="mb-1 flex items-center justify-between text-xs text-slate-400">
        <span>Confidence</span>
        <span className="font-mono text-slate-300">{pct}%</span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
        <div
          className={`h-full rounded-full ${color} transition-all duration-700`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

function TraceItem({ entry }) {
  const time = entry.timestamp ? entry.timestamp.split("T")[1] : "";
  return (
    <li className="flex gap-3">
      <div className="mt-1 flex flex-col items-center">
        <span className="h-2 w-2 rounded-full bg-indigo-400/70" />
        <span className="mt-1 w-px flex-1 bg-slate-800" />
      </div>
      <div className="pb-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm font-medium text-slate-200">
            {entry.agent}
          </span>
          <span
            className={`rounded px-1.5 py-0.5 text-[10px] font-medium ring-1 ${ratingClass(
              entry.rating
            )}`}
          >
            {entry.rating}
          </span>
          {time && (
            <span className="font-mono text-[10px] text-slate-600">{time}</span>
          )}
        </div>
        <p className="mt-1 text-xs leading-relaxed text-slate-400">
          {entry.reasoning}
        </p>
      </div>
    </li>
  );
}

export default function ResultPanel({ result }) {
  const [open, setOpen] = useState(true);
  if (!result || !result.decision) return null;

  const meta = DECISION_META[result.decision] || {};

  return (
    <div className="animate-fade-up rounded-2xl border border-slate-800 bg-slate-900/50 p-5">
      <div className="mb-4 flex items-center gap-2">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
          Recommendation
        </h2>
      </div>

      <div
        className={`rounded-xl border ${meta.ring} ${meta.bg} p-4 ring-1 ${meta.ring}`}
      >
        <div className="flex items-center gap-2">
          <span className={`h-2.5 w-2.5 rounded-full ${meta.dot}`} />
          <span className={`text-lg font-semibold ${meta.accent}`}>
            {meta.label}
          </span>
        </div>
        <p className="mt-1 text-sm text-slate-300">{result.reasoning}</p>
        <p className="mt-1 text-xs text-slate-500">{meta.blurb}</p>
      </div>

      <div className="mt-4">
        <ConfidenceBar value={result.confidence} />
      </div>

      <div className="mt-5">
        <button
          onClick={() => setOpen((v) => !v)}
          className="flex w-full items-center justify-between text-left text-xs font-semibold uppercase tracking-wider text-slate-400 hover:text-slate-200"
        >
          <span>Explainability Trace ({result.trace?.length || 0})</span>
          <span className="text-slate-500">{open ? "Hide" : "Show"}</span>
        </button>
        {open && (
          <ul className="mt-3">
            {(result.trace || []).map((entry, i) => (
              <TraceItem key={i} entry={entry} />
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
