import { motion } from "framer-motion";
import {
  ArrowRight,
  BrainCircuit,
  Database,
  GitBranch,
  LockKeyhole,
  Network,
  ShieldCheck,
} from "lucide-react";
import type { HealthResponse, MetricsResponse, ScenarioSummary } from "../types";
import { formatNumber } from "../utils";
import type { PageKey } from "../components/Layout";

interface HomePageProps {
  health: HealthResponse | null;
  metrics: MetricsResponse | null;
  scenarios: ScenarioSummary[];
  onNavigate: (page: PageKey) => void;
}

const FEATURES = [
  {
    icon: Network,
    title: "Four-specialist pipeline",
    body: "Intake validation, Random Forest profile model, GRU transaction model and a Logistic Regression fusion model run in a fixed auditable order.",
  },
  {
    icon: GitBranch,
    title: "Deterministic orchestration",
    body: "A plain Python coordinator handles the no-history branch and degraded states without adding opaque orchestration machinery.",
  },
  {
    icon: Database,
    title: "Real held-out records",
    body: "Demo scenarios read actual applicants from the local datasets. The training label is stripped before any response leaves the API.",
  },
  {
    icon: LockKeyhole,
    title: "Separated explanation layer",
    body: "Optional Ollama explanations receive frozen outputs only. They cannot change probabilities, thresholds or the policy recommendation.",
  },
];

export default function HomePage({
  health,
  metrics,
  scenarios,
  onNavigate,
}: HomePageProps) {
  const modelsOnline = health ? Object.values(health.models).filter(Boolean).length : 0;

  return (
    <div className="space-y-8">
      <section className="grid-texture panel relative overflow-hidden rounded-[32px] px-6 py-12 sm:px-12 sm:py-16">
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="relative max-w-3xl"
        >
          <div className="inline-flex items-center gap-2 rounded-full border border-teal-300/20 bg-teal-300/5 px-3 py-1.5 text-[11px] uppercase tracking-[0.18em] text-teal-200">
            <ShieldCheck className="size-3.5" /> Research platform · real inference
          </div>
          <h2 className="mt-6 text-4xl font-semibold leading-[1.08] tracking-tight text-white sm:text-6xl">
            Credit risk, <span className="gradient-text">decomposed.</span>
          </h2>
          <p className="mt-6 max-w-2xl text-base leading-relaxed text-slate-400 sm:text-lg">
            Evaluate an applicant through four independent agents, inspect every
            intermediate probability, and receive a grounded explanation that never
            rewrites the model output.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => onNavigate("evaluate")}
              className="group inline-flex items-center gap-2 rounded-xl bg-teal-200 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-teal-100"
            >
              Run an assessment
              <ArrowRight className="size-4 transition group-hover:translate-x-1" />
            </button>
            <button
              type="button"
              onClick={() => onNavigate("models")}
              className="rounded-xl border border-white/15 bg-white/5 px-5 py-3 text-sm text-slate-200 transition hover:bg-white/10"
            >
              Inspect model metrics
            </button>
          </div>
        </motion.div>
      </section>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          {
            label: "Models online",
            value: health ? `${modelsOnline}/3` : "—",
            detail: "GRU · RF · LR",
          },
          {
            label: "Demo scenarios",
            value: scenarios.length ? String(scenarios.length) : "—",
            detail: "real held-out applicants",
          },
          {
            label: "Decision PR-AUC",
            value: formatNumber(metrics?.decision.test.pr_auc, 3),
            detail: "saved test artifact",
          },
          {
            label: "Decision ROC-AUC",
            value: formatNumber(metrics?.decision.test.roc_auc, 3),
            detail: "saved test artifact",
          },
        ].map((stat, index) => (
          <motion.div
            key={stat.label}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.06 }}
            className="panel rounded-2xl p-5"
          >
            <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{stat.label}</p>
            <p className="mt-3 text-3xl font-semibold text-white">{stat.value}</p>
            <p className="mt-1 text-xs text-slate-500">{stat.detail}</p>
          </motion.div>
        ))}
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        {FEATURES.map((feature) => {
          const Icon = feature.icon;
          return (
            <div key={feature.title} className="panel-soft rounded-2xl p-6">
              <div className="flex items-center gap-3">
                <div className="grid size-10 place-items-center rounded-xl bg-teal-300/10 text-teal-200">
                  <Icon className="size-4" />
                </div>
                <h3 className="text-base font-medium text-white">{feature.title}</h3>
              </div>
              <p className="mt-4 text-sm leading-relaxed text-slate-400">{feature.body}</p>
            </div>
          );
        })}
      </section>

      <section className="panel rounded-3xl p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-[11px] uppercase tracking-[0.2em] text-teal-200/70">
              Recommended starting point
            </p>
            <h3 className="mt-2 text-xl font-semibold text-white">
              Profile-only versus full transaction history
            </h3>
          </div>
          <BrainCircuit className="size-8 text-slate-600" />
        </div>
        <div className="mt-6 grid gap-3 sm:grid-cols-3">
          {scenarios.map((scenario) => (
            <button
              key={scenario.id}
              type="button"
              onClick={() => onNavigate("evaluate")}
              className="rounded-2xl border border-white/10 bg-white/5 p-4 text-left transition hover:border-teal-300/30 hover:bg-white/10"
            >
              <p className="text-sm font-medium text-white">{scenario.title}</p>
              <p className="mono mt-1 text-xs text-teal-200/70">ID {scenario.applicant_id}</p>
              <p className="mt-3 text-xs leading-relaxed text-slate-500">
                {scenario.has_transaction_history ? "With GRU history" : "No-card-history route"}
              </p>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
