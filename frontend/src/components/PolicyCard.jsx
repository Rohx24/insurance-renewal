export default function PolicyCard({ policy, selected, onSelect, disabled }) {
  return (
    <button
      onClick={() => onSelect(policy.policy_id)}
      disabled={disabled}
      className={[
        "w-full text-left rounded-xl border px-4 py-3 transition-all",
        "focus:outline-none focus:ring-2 focus:ring-indigo-500/40",
        disabled ? "opacity-50 cursor-not-allowed" : "hover:border-slate-600",
        selected
          ? "border-indigo-500/70 bg-indigo-500/10 shadow-[0_0_0_1px_rgba(99,102,241,0.3)]"
          : "border-slate-800 bg-slate-900/40",
      ].join(" ")}
    >
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0">
          <div className="truncate text-sm font-medium text-slate-100">
            {policy.holder}
          </div>
          <div className="truncate text-xs text-slate-400">{policy.product}</div>
        </div>
        <div className="text-right">
          <div className="font-mono text-[11px] text-slate-500">
            {policy.policy_id}
          </div>
          <div className="text-sm font-semibold text-slate-200">
            ${policy.current_premium.toLocaleString()}
          </div>
        </div>
      </div>
    </button>
  );
}
