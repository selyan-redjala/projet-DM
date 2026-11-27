import { Activity, GitCompareArrows, Layers3, Scale } from "lucide-react";
import MetricsPanel from "../components/MetricsPanel";
import type { MetricsResponse, RuntimeConfig } from "../types";
import { formatNumber } from "../utils";

interface ModelsPageProps {
  metrics: MetricsResponse | null;
  config: RuntimeConfig | null;
}

export default function ModelsPage({ metrics, config }: ModelsPageProps) {
  const thresholds = [
    { label: "Transaction GRU", value: metrics?.transaction.threshold, note: "saved evaluation JSON" },
    { label: "Profile Random Forest", value: metrics?.profile.threshold, note: "validation-selected" },
    { label: "Decision Logistic Regression", value: metrics?.decision.threshold, note: "validation-selected" },
  ];

  return (
    <div className="space-y-6">
      <section className="panel rounded-3xl p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-[11px] uppercase tracking-[0.2em] text-teal-200/70">
              Model intelligence
            </p>
            <h2 className="mt-2 text-2xl font-semibold text-white">
              Three preserved models, one auditable fusion layer
            </h2>
          </div>
          <Layers3 className="size-9 text-slate-600" />
        </div>
        <p className="mt-4 max-w-3xl text-sm leading-relaxed text-slate-400">
          No model was retrained for this interface. The platform loads the exact saved
          artifacts, applies their original preprocessing and thresholds, and exposes each
          intermediate probability before the final Logistic Regression output.
        </p>
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        {thresholds.map((item, index) => (
          <div key={item.label} className="panel rounded-2xl p-5">
            <div className="flex items-center justify-between">
              <p className="text-xs text-slate-500">{item.label}</p>
              {index === 0 ? <Activity className="size-4 text-sky-300" /> : null}
              {index === 1 ? <GitCompareArrows className="size-4 text-teal-300" /> : null}
              {index === 2 ? <Scale className="size-4 text-violet-300" /> : null}
            </div>
            <p className="mono mt-4 text-xl text-white">{formatNumber(item.value, 6)}</p>
            <p className="mt-1 text-[11px] text-slate-600">{item.note}</p>
          </div>
        ))}
      </section>

      <section>
        <h3 className="mb-4 text-lg font-medium text-white">Held-out performance</h3>
        <MetricsPanel metrics={metrics} />
      </section>

      {config && (
        <section className="panel rounded-3xl p-6">
          <p className="text-[11px] uppercase tracking-[0.2em] text-slate-500">
            Educational policy configuration
          </p>
          <div className="mt-4 grid gap-4 sm:grid-cols-3">
            <div>
              <p className="text-xs text-slate-500">Approve at or below</p>
              <p className="mono mt-1 text-sm text-teal-200">
                threshold − {config.policy.approve_margin}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Reject at or above</p>
              <p className="mono mt-1 text-sm text-rose-200">
                threshold + {config.policy.reject_margin}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Status</p>
              <p className="mt-1 text-sm text-amber-100">Educational / configurable</p>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
