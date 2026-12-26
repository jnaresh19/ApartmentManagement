import { cn } from "../../lib/utils.js";

const styles = {
  DONE: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  PARTIAL: "bg-amber-50 text-amber-700 ring-amber-600/20",
  PENDING: "bg-rose-50 text-rose-700 ring-rose-600/20",
};

export function Badge({ status, className, children }) {
  return (
    <span className={cn("inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset", styles[status] || "bg-slate-100 text-slate-700 ring-slate-500/20", className)}>
      {children || status}
    </span>
  );
}
