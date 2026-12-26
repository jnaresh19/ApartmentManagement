import { cn } from "../../lib/utils.js";

export function Button({ className, variant = "default", ...props }) {
  const variants = {
    default: "bg-brand text-white hover:bg-blue-700",
    outline: "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50",
    ghost: "text-slate-600 hover:bg-slate-100",
  };
  return (
    <button
      className={cn("inline-flex h-10 items-center justify-center gap-2 rounded-xl px-4 text-sm font-semibold transition-colors disabled:pointer-events-none disabled:opacity-50", variants[variant], className)}
      {...props}
    />
  );
}
