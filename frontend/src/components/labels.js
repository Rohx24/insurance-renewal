// Central place for the color language + human labels used across the UI.

// Rating verdict -> tailwind classes.
export const RATING_STYLE = {
  improving: "text-emerald-300 bg-emerald-500/10 ring-emerald-500/30",
  stable: "text-sky-300 bg-sky-500/10 ring-sky-500/30",
  worsening: "text-rose-300 bg-rose-500/10 ring-rose-500/30",
  fair: "text-emerald-300 bg-emerald-500/10 ring-emerald-500/30",
  underpriced: "text-amber-300 bg-amber-500/10 ring-amber-500/30",
  overpriced: "text-amber-300 bg-amber-500/10 ring-amber-500/30",
  pass: "text-emerald-300 bg-emerald-500/10 ring-emerald-500/30",
  flag: "text-rose-300 bg-rose-500/10 ring-rose-500/30",
};

// Final decision -> presentation.
export const DECISION_META = {
  auto_approve: {
    label: "Auto-Approve",
    accent: "text-emerald-300",
    ring: "ring-emerald-500/40",
    bg: "bg-emerald-500/10",
    dot: "bg-emerald-400",
    blurb: "Low risk, fairly priced, compliant — renew automatically.",
  },
  recommend_adjustment: {
    label: "Recommend Adjustment",
    accent: "text-amber-300",
    ring: "ring-amber-500/40",
    bg: "bg-amber-500/10",
    dot: "bg-amber-400",
    blurb: "Renewable, but the premium should move toward market.",
  },
  flag_for_human_review: {
    label: "Flag for Human Review",
    accent: "text-rose-300",
    ring: "ring-rose-500/40",
    bg: "bg-rose-500/10",
    dot: "bg-rose-400",
    blurb: "A human underwriter must make the final call.",
  },
};

export const STATUS_META = {
  idle: { label: "Idle", dot: "bg-slate-600", text: "text-slate-500" },
  queued: { label: "Queued", dot: "bg-slate-500", text: "text-slate-400" },
  running: { label: "Running", dot: "bg-amber-400", text: "text-amber-300" },
  complete: { label: "Complete", dot: "bg-emerald-400", text: "text-emerald-300" },
};

export function ratingClass(rating) {
  return (
    RATING_STYLE[rating] || "text-slate-300 bg-slate-500/10 ring-slate-500/30"
  );
}
