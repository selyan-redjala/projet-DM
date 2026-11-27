import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  AlertCircle,
  CircleDot,
  Cpu,
  FileJson2,
  Play,
  ShieldAlert,
  Workflow,
} from "lucide-react";
import { api } from "../api";
import ExplanationCard from "../components/ExplanationCard";
import PipelineTimeline from "../components/PipelineTimeline";
import ProbabilityMeter from "../components/ProbabilityMeter";
import StatusBadge from "../components/StatusBadge";
import type { AgentResult, EvaluationResult, ScenarioSummary } from "../types";
import {
  formatNumber,
  formatPercent,
  recommendationLabel,
  recommendationTone,
  toneClasses,
} from "../utils";

interface EvaluatePageProps {
  scenarios: ScenarioSummary[];
}

function AgentCard({
  title,
  result,
  detail,
}: {
  title: string;
  result: AgentResult | null;
  detail?: string;
}) {
  return (
    <div className="panel-soft rounded-2xl p-5">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm font-medium text-white">{title}</p>
        {result ? <StatusBadge status={result.status} /> : null}
      </div>
      <p className="mono mt-4 text-2xl text-white">
        {formatPercent(result?.default_probability)}
      </p>
      <div className="mt-3 grid grid-cols-2 gap-3 text-xs">
        <div>
          <p className="text-slate-600">Threshold</p>
          <p className="mono mt-0.5 text-slate-300">{formatNumber(result?.threshold, 6)}</p>
        </div>
        <div>
          <p className="text-slate-600">Label</p>
          <p className="mt-0.5 text-slate-300">{result?.risk_label ?? "—"}</p>
        </div>
      </div>
      {detail && <p className="mt-3 text-[11px] leading-relaxed text-slate-500">{detail}</p>}
      {result?.error && (
        <p className="mt-3 rounded-lg bg-rose-400/10 p-2 text-[11px] text-rose-200">
          {result.error}
        </p>
      )}
    </div>
  );
}

export default function EvaluatePage({ scenarios }: EvaluatePageProps) {
  const [mode, setMode] = useState<"scenario" | "custom">("scenario");
  const [selectedId, setSelectedId] = useState("");
  const [customText, setCustomText] = useState(
    JSON.stringify(
      {
        applicant_id: null,
        applicant_data: {},
        transaction_history: null,
        explanation_enabled: true,
      },
      null,
      2,
    ),
  );
  const [result, setResult] = useState<EvaluationResult | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!selectedId && scenarios.length > 0) setSelectedId(scenarios[0].id);
  }, [scenarios, selectedId]);

  async function runEvaluation() {
    setRunning(true);
    setError(null);
    setResult(null);
    try {
      if (mode === "scenario") {
        if (!selectedId) throw new Error("Select a demo scenario first.");
        setResult(await api.evaluateScenario(selectedId));
      } else {
        const payload = JSON.parse(customText) as Record<string, unknown>;
        setResult(await api.evaluatePayload(payload));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evaluation failed.");
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="grid gap-6 xl:grid-cols-[380px_minmax(0,1fr)]">
      <div className="space-y-5">
        <div className="panel rounded-3xl p-5">
          <div className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 p-1">
            <button
              type="button"
              onClick={() => setMode("scenario")}
              className={`flex flex-1 items-center justify-center gap-2 rounded-lg px-3 py-2 text-xs transition ${
                mode === "scenario" ? "bg-white/10 text-white" : "text-slate-500"
              }`}
            >
              <CircleDot className="size-3.5" /> Demo records
            </button>
            <button
              type="button"
              onClick={() => setMode("custom")}
              className={`flex flex-1 items-center justify-center gap-2 rounded-lg px-3 py-2 text-xs transition ${
                mode === "custom" ? "bg-white/10 text-white" : "text-slate-500"
              }`}
            >
              <FileJson2 className="size-3.5" /> Custom JSON
            </button>
          </div>

          {mode === "scenario" ? (
            <div className="mt-5 space-y-3">
              {scenarios.length === 0 && (
                <p className="text-sm text-slate-500">Loading demo scenarios…</p>
              )}
              {scenarios.map((scenario) => {
                const active = scenario.id === selectedId;
                return (
                  <button
                    key={scenario.id}
                    type="button"
                    onClick={() => setSelectedId(scenario.id)}
                    className={`w-full rounded-2xl border p-4 text-left transition ${
                      active
                        ? "border-teal-300/40 bg-teal-300/10"
                        : "border-white/10 bg-white/[0.03] hover:bg-white/[0.06]"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-medium text-white">{scenario.title}</p>
                      <span className="mono text-[10px] text-slate-500">
                        {scenario.applicant_id}
                      </span>
                    </div>
                    <p className="mt-2 text-xs leading-relaxed text-slate-500">
                      {scenario.description}
                    </p>
                    <p className="mt-3 text-[10px] uppercase tracking-widest text-teal-200/70">
                      {scenario.has_transaction_history ? "full agent chain" : "no-history branch"}
                    </p>
                  </button>
                );
              })}
            </div>
          ) : (
            <div className="mt-5">
              <label className="text-[11px] uppercase tracking-[0.18em] text-slate-500" htmlFor="payload">
                Evaluation request
              </label>
              <textarea
                id="payload"
                value={customText}
                onChange={(event) => setCustomText(event.target.value)}
                spellCheck={false}
                className="mono mt-2 h-72 w-full resize-y rounded-xl border border-white/10 bg-[#060a13]/80 p-3 text-xs leading-relaxed text-slate-200"
              />
              <p className="mt-2 text-[11px] leading-relaxed text-slate-600">
                Paste a real Home Credit-shaped record. TARGET is rejected client-side and server-side.
              </p>
            </div>
          )}

          <button
            type="button"
            onClick={runEvaluation}
            disabled={running}
            className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-teal-200 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-teal-100 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {running ? (
              <>
                <Cpu className="size-4 animate-pulse" /> Running agents…
              </>
            ) : (
              <>
                <Play className="size-4" /> Run assessment
              </>
            )}
          </button>
        </div>

        <div className="panel-soft rounded-2xl p-5 text-xs leading-relaxed text-slate-500">
          <p className="flex items-center gap-2 font-medium text-slate-300">
            <ShieldAlert className="size-4 text-amber-200" /> Educational use only
          </p>
          <p className="mt-3">
            Probabilities come from the trained models. The approve/reject/manual-review
            recommendation comes from a separate configurable policy and is not a
            validated lending standard.
          </p>
        </div>
      </div>

      <div className="min-w-0 space-y-5">
        {error && (
          <div className="flex items-start gap-3 rounded-2xl border border-rose-300/25 bg-rose-300/10 p-4 text-sm text-rose-100">
            <AlertCircle className="mt-0.5 size-4 shrink-0" />
            {error}
          </div>
        )}

        {running && (
          <div className="space-y-5">
            <div className="panel rounded-3xl p-6 text-sm text-slate-400">
              <p className="flex items-center gap-2 text-white">
                <Workflow className="size-4 text-teal-200" /> Executing deterministic pipeline…
              </p>
              <p className="mt-2">Live models are loading and inference is in progress.</p>
            </div>
            <PipelineTimeline statuses={{}} running />
          </div>
        )}

        {!running && !result && !error && (
          <div className="panel grid min-h-[420px] place-items-center rounded-3xl p-8 text-center">
            <div>
              <div className="mx-auto grid size-14 place-items-center rounded-2xl bg-teal-300/10">
                <Workflow className="size-6 text-teal-200" />
              </div>
              <p className="mt-5 text-lg text-white">Ready for assessment</p>
              <p className="mt-2 max-w-md text-sm text-slate-500">
                Select a real applicant scenario or supply a JSON request, then run the pipeline.
              </p>
            </div>
          </div>
        )}

        {result && (
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-5"
          >
            <div className="panel rounded-3xl p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-[11px] uppercase tracking-[0.2em] text-slate-500">
                    Applicant {result.applicant_id ?? "—"}
                  </p>
                  <p className="mt-1 text-sm text-slate-300">
                    Evaluation {result.evaluation_status.replaceAll("_", " ")}
                  </p>
                </div>
                <span className={`rounded-full border px-3 py-1.5 text-xs font-medium ${toneClasses(recommendationTone(result.business_recommendation.recommendation))}`}>
                  {recommendationLabel(result.business_recommendation.recommendation)}
                </span>
              </div>
              <p className="mt-4 text-xs leading-relaxed text-slate-500">
                {result.business_recommendation.reason}
              </p>
            </div>

            <div className="grid gap-5 lg:grid-cols-2">
              <ProbabilityMeter
                probability={result.final_decision.default_probability}
                threshold={result.final_decision.threshold}
                recommendation={result.business_recommendation.recommendation}
              />
              <ExplanationCard explanation={result.explanation} />
            </div>

            <PipelineTimeline statuses={result.statuses} running={false} />

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <AgentCard title="Application intake" result={result.application_validation} />
              <AgentCard title="Profile · Random Forest" result={result.profile_assessment} />
              <AgentCard
                title="Transaction · GRU"
                result={result.transaction_assessment}
                detail={
                  typeof result.transaction_assessment.sequence_length === "number"
                    ? `${result.transaction_assessment.sequence_length} monthly observations`
                    : undefined
                }
              />
              <AgentCard title="Decision · Logistic Regression" result={result.final_decision} />
            </div>

            {result.warnings.length > 0 && (
              <div className="panel-soft rounded-2xl p-5">
                <p className="text-[11px] uppercase tracking-[0.18em] text-amber-200/80">
                  Audit notes
                </p>
                <ul className="mt-3 space-y-2 text-xs text-slate-400">
                  {result.warnings.map((warning, index) => (
                    <li key={`${warning}-${index}`}>• {warning}</li>
                  ))}
                </ul>
              </div>
            )}
          </motion.div>
        )}
      </div>
    </div>
  );
}
