import type { ReactNode } from "react";
import { AlertCircle, CheckCircle2, Info, LoaderCircle } from "lucide-react";
import { formatNumber } from "../utils";

export function Panel({
  eyebrow,
  title,
  action,
  children,
  className = "",
  quiet = false,
}: {
  eyebrow?: string;
  title?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
  quiet?: boolean;
}) {
  return (
    <section className={`${quiet ? "panel-quiet" : "panel"} p-5 sm:p-6 ${className}`}>
      {(eyebrow || title || action) && (
        <header className="mb-5 flex flex-wrap items-start justify-between gap-4 border-b border-[var(--line)] pb-4">
          <div>
            {eyebrow && <p className="eyebrow">{eyebrow}</p>}
            {title && <h2 className="subtle-title mt-2">{title}</h2>}
          </div>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}

export function Tabs<T extends string>({
  items,
  value,
  onChange,
}: {
  items: ReadonlyArray<{ key: T; label: string }>;
  value: T;
  onChange: (key: T) => void;
}) {
  return (
    <div className="flex gap-6 overflow-x-auto border-b border-[var(--line)]" role="tablist">
      {items.map((item) => (
        <button
          key={item.key}
          type="button"
          role="tab"
          aria-selected={value === item.key}
          data-active={value === item.key}
          className="tab"
          onClick={() => onChange(item.key)}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}

export function StateNote({
  kind,
  title,
  children,
}: {
  kind: "error" | "success" | "info" | "loading";
  title?: string;
  children: ReactNode;
}) {
  const Icon =
    kind === "error" ? AlertCircle : kind === "success" ? CheckCircle2 : kind === "loading" ? LoaderCircle : Info;
  const tone =
    kind === "error"
      ? "var(--negative)"
      : kind === "success"
        ? "var(--positive)"
        : kind === "loading"
          ? "var(--accent)"
          : "var(--muted)";
  return (
    <div className="flex gap-3 border border-[var(--line)] bg-[var(--surface-2)] p-4 text-sm">
      <Icon className="mt-0.5 size-4 shrink-0 animate-none" style={{ color: tone }} />
      <div className="min-w-0">
        {title && <p className="font-medium">{title}</p>}
        <div className="muted mt-1 text-xs leading-relaxed">{children}</div>
      </div>
    </div>
  );
}

export function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: ReactNode;
}) {
  return (
    <label className="block min-w-0">
      <span className="label">{label}</span>
      {children}
      {hint && <span className="faint mt-1 block text-[10px] leading-relaxed">{hint}</span>}
    </label>
  );
}

export function KeyValue({
  label,
  value,
  mono = true,
}: {
  label: string;
  value: ReactNode;
  mono?: boolean;
}) {
  return (
    <div className="min-w-0 border-l border-[var(--line)] pl-3">
      <p className="label">{label}</p>
      <p className={`mt-1 break-words text-sm ${mono ? "mono" : ""}`}>{value ?? "—"}</p>
    </div>
  );
}

export function MetricTile({
  label,
  value,
  detail,
  tone,
}: {
  label: string;
  value: string;
  detail?: string;
  tone?: "positive" | "negative" | "warning";
}) {
  const color =
    tone === "positive"
      ? "var(--positive)"
      : tone === "negative"
        ? "var(--negative)"
        : tone === "warning"
          ? "var(--warning)"
          : "var(--ink)";
  return (
    <div className="panel-quiet p-4">
      <p className="eyebrow">{label}</p>
      <p className="number-strip mt-3 text-2xl" style={{ color }}>
        {value}
      </p>
      {detail && <p className="muted mt-2 text-[11px] leading-relaxed">{detail}</p>}
    </div>
  );
}

export function Toggle({
  checked,
  onChange,
  label,
  description,
}: {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label: string;
  description?: string;
}) {
  return (
    <label className="flex cursor-pointer items-start gap-3 border border-[var(--line)] p-3 text-sm">
      <input
        type="checkbox"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="mt-0.5 accent-[var(--accent)]"
      />
      <span>
        <span className="block">{label}</span>
        {description && <span className="muted mt-1 block text-[11px] leading-relaxed">{description}</span>}
      </span>
    </label>
  );
}

export function ConfusionMatrix({
  matrix,
  labels = ["Non-default (0)", "Default (1)"],
}: {
  matrix: unknown;
  labels?: [string, string];
}) {
  const rows = Array.isArray(matrix) && matrix.length === 2 && matrix.every((row) => Array.isArray(row) && row.length === 2)
    ? (matrix as number[][])
    : null;
  if (!rows) return <p className="muted text-xs">No saved confusion matrix for this split.</p>;
  return (
    <div className="overflow-x-auto">
      <table className="data-table">
        <thead>
          <tr>
            <th />
            <th>Predicted {labels[0]}</th>
            <th>Predicted {labels[1]}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={index}>
              <th className="text-left">Actual {labels[index]}</th>
              {row.map((cell, cellIndex) => (
                <td key={cellIndex} className="number-strip text-base">
                  {cell.toLocaleString()}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ProbabilityBar({
  value,
  threshold,
  label,
}: {
  value: number | null | undefined;
  threshold?: number | null;
  label?: string;
}) {
  const pct = typeof value === "number" && Number.isFinite(value) ? Math.min(100, Math.max(0, value * 100)) : null;
  const thresholdPct = typeof threshold === "number" && Number.isFinite(threshold) ? threshold * 100 : null;
  return (
    <div>
      {label && <p className="label">{label}</p>}
      <div className="relative h-2 w-full bg-[var(--surface-3)]">
        {pct !== null && <div className="h-full bg-[var(--accent)]" style={{ width: `${pct}%` }} />}
        {thresholdPct !== null && (
          <span
            className="absolute top-[-4px] h-4 w-px bg-[var(--ink)]"
            style={{ left: `${Math.min(100, Math.max(0, thresholdPct))}%` }}
            aria-hidden
          />
        )}
      </div>
      <div className="mt-2 flex justify-between font-mono text-[10px] text-[var(--muted)]">
        <span>0.000</span>
        <span>{pct === null ? "unavailable" : formatNumber(value, 6)}</span>
        <span>1.000</span>
      </div>
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="panel grid min-h-[280px] place-items-center p-8 text-center">
      <div className="max-w-md">
        <p className="subtle-title">{title}</p>
        <p className="muted mt-3 text-sm leading-relaxed">{children}</p>
      </div>
    </div>
  );
}

export function PageIntro({
  index,
  title,
  description,
  aside,
}: {
  index: string;
  title: string;
  description: string;
  aside?: ReactNode;
}) {
  return (
    <div className="mb-7 flex flex-wrap items-end justify-between gap-6 border-b border-[var(--line)] pb-7">
      <div className="max-w-3xl">
        <p className="eyebrow">Workspace {index}</p>
        <h1 className="section-title mt-3">{title}</h1>
        <p className="muted mt-3 text-sm leading-relaxed">{description}</p>
      </div>
      {aside}
    </div>
  );
}
