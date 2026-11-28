interface StatusBadgeProps {
  status: string;
}

const STATUS_STYLES: Record<string, string> = {
  predicted: "border-teal-300/30 bg-teal-300/10 text-teal-200",
  valid: "border-teal-300/30 bg-teal-300/10 text-teal-200",
  valid_with_warnings: "border-amber-300/30 bg-amber-300/10 text-amber-100",
  no_history: "border-sky-300/30 bg-sky-300/10 text-sky-200",
  completed: "border-teal-300/30 bg-teal-300/10 text-teal-200",
  degraded: "border-amber-300/30 bg-amber-300/10 text-amber-100",
  not_configured: "border-slate-300/20 bg-slate-300/5 text-slate-300",
  disabled: "border-slate-300/20 bg-slate-300/5 text-slate-300",
};

export default function StatusBadge({ status }: StatusBadgeProps) {
  const style = STATUS_STYLES[status] ?? "border-rose-300/25 bg-rose-300/10 text-rose-200";
  return (
    <span className={`rounded-full border px-2.5 py-1 text-[11px] font-medium ${style}`}>
      {status.replaceAll("_", " ")}
    </span>
  );
}
