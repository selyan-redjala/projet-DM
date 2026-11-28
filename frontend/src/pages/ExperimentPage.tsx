import { useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowRight,
  FlaskConical,
  GitCompareArrows,
  Play,
  Split,
} from "lucide-react";
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, assertNoTarget } from "../api";
import { EmptyState, Field, KeyValue, PageIntro, Panel, StateNote, Tabs } from "../components/ui";
import type {
  AssessmentRecord,
  CatalogResponse,
  EvaluationPayload,
  EvaluationResult,
  RuntimeConfig,
  ScenarioSummary,
  WorkspaceKey,
} from "../types";
import { formatNumber, formatPercent, recommendationLabel } from "../utils";
import {
  applyHistoryOperation,
  ChartScale,
  clamp01,
  formatProbabilityPointDelta,
  hasUsableHistory,
  HistoryOperation,
  hypotheticalPolicy,
  normalizeHistory,
  probabilityClass,
  savedThreshold,
  sensitivityData as buildSensitivityData,
  thresholdChartDomain,
} from "../experimentHelpers";
import { deriveAssessmentLabel, compactAssessmentLabel } from "../labels";

type ExperimentTab = "compare" | "modify" | "threshold" | "history";

interface ExperimentPageProps {
  catalog: CatalogResponse | null;
  assessments: AssessmentRecord[];
  scenarios: ScenarioSummary[];
  config: RuntimeConfig | null;
  onAssessment: (record: AssessmentRecord) => void;
  onNavigate: (workspace: WorkspaceKey) => void;
  onRemoveAssessment: (id: string) => void;
  onClearAssessments: () => void;
}

function asNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function makeId(): string {
  return typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : `experiment-${Date.now()}-${Math.random()}`;
}

function probability(result: EvaluationResult | undefined): number | null {
  const value = result?.final_decision.default_probability;
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

export default function ExperimentPage({
  catalog,
  assessments,
  scenarios,
  config,
  onAssessment,
  onNavigate,
  onRemoveAssessment,
  onClearAssessments,
}: ExperimentPageProps) {
  const [tab, setTab] = useState<ExperimentTab>("compare");
  const [leftId, setLeftId] = useState("");
  const [rightId, setRightId] = useState("");
  const [selectedId, setSelectedId] = useState("");
  const [modFeature, setModFeature] = useState("");
  const [modValue, setModValue] = useState("");
  const [historyOperation, setHistoryOperation] = useState<HistoryOperation>("none");
  const [dpdValue, setDpdValue] = useState(0);
  const [threshold, setThreshold] = useState(0.5);
  const [chartScale, setChartScale] = useState<ChartScale>("full");
  const [detailId, setDetailId] = useState("");
  const [confirmClear, setConfirmClear] = useState(false);
  const thresholdSyncedId = useRef("");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    if (assessments.length === 0) {
      if (leftId) setLeftId("");
      if (rightId) setRightId("");
      if (selectedId) setSelectedId("");
      return;
    }
    const ids = new Set(assessments.map((item) => item.id));
    const nextLeft = leftId && ids.has(leftId) ? leftId : assessments[0].id;
    const nextRight =
      rightId && ids.has(rightId)
        ? rightId
        : assessments.length > 1
          ? (assessments.find((item) => item.id !== nextLeft) ?? assessments[0]).id
          : "";
    const nextSelected = selectedId && ids.has(selectedId) ? selectedId : assessments[0].id;
    if (nextLeft !== leftId) setLeftId(nextLeft);
    if (nextRight !== rightId) setRightId(nextRight);
    if (nextSelected !== selectedId) setSelectedId(nextSelected);
  }, [assessments, leftId, rightId, selectedId]);

  useEffect(() => {
    if (!modFeature && catalog?.profile.features.length) {
      setModFeature(catalog.profile.features[0].name);
      setModValue(String(catalog.profile.features[0].median ?? catalog.profile.features[0].categories?.[0] ?? ""));
    }
  }, [catalog, modFeature]);

  // Load the selected assessment's frozen operating point without overwriting
  // slider edits caused by unrelated re-renders.
  useEffect(() => {
    if (!selectedId || thresholdSyncedId.current === selectedId) return;
    const record = assessments.find((item) => item.id === selectedId);
    if (!record) return;
    thresholdSyncedId.current = selectedId;
    setThreshold(savedThreshold(record.result.final_decision.threshold));
  }, [assessments, selectedId]);

  const left = assessments.find((item) => item.id === leftId) ?? null;
  const right = assessments.find((item) => item.id === rightId) ?? null;
  const selected = assessments.find((item) => item.id === selectedId) ?? null;
  const activeFeature = catalog?.profile.features.find((feature) => feature.name === modFeature) ?? null;
  const selectedProbability = probability(selected?.result);
  const hypotheticalRecommendation = hypotheticalPolicy(
    selectedProbability,
    threshold,
    config?.policy.approve_margin ?? 0.02,
    config?.policy.reject_margin ?? 0.05,
  );
  const chartDomain = useMemo(
    () => thresholdChartDomain(chartScale, selectedProbability),
    [chartScale, selectedProbability],
  );
  const detail = assessments.find((item) => item.id === detailId) ?? null;

  const comparisonRows = useMemo(() => {
    if (!left || !right) return [];
    const lp = probability(left.result);
    const rp = probability(right.result);
    return [
      ["Default probability", formatPercent(lp, 4), formatPercent(rp, 4), formatProbabilityPointDelta(rp, lp)],
      ["Final threshold", formatNumber(left.result.final_decision.threshold, 6), formatNumber(right.result.final_decision.threshold, 6), "—"],
      ["Threshold class", String(left.result.final_decision.risk_label ?? "—"), String(right.result.final_decision.risk_label ?? "—"), "—"],
      ["Policy recommendation", recommendationLabel(left.result.business_recommendation.recommendation), recommendationLabel(right.result.business_recommendation.recommendation), "—"],
      ["Transaction status", String(left.result.transaction_assessment.status ?? "—"), String(right.result.transaction_assessment.status ?? "—"), "—"],
      ["Evaluation status", left.result.evaluation_status, right.result.evaluation_status, "—"],
    ];
  }, [left, right]);

  async function resolvePayload(record: AssessmentRecord): Promise<EvaluationPayload> {
    let application = record.request.applicant_data;
    let history = normalizeHistory(record.request.transaction_history);
    if (!application || Object.keys(application).length === 0) {
      const scenarioId = record.request.source_label;
      if (!scenarioId) throw new Error("This assessment did not retain an editable input payload.");
      const detail = await api.scenario(scenarioId);
      application = detail.application;
      history = normalizeHistory(detail.transaction_history);
    }
    assertNoTarget(application);
    if (history) assertNoTarget(history);
    return {
      applicant_id: record.request.applicant_id ?? asNumber(application.SK_ID_CURR),
      applicant_data: application,
      transaction_history: history,
      explanation_enabled: true,
    };
  }

  async function runVariant(payload: EvaluationPayload, label: string): Promise<AssessmentRecord | null> {
    try {
      const result = await api.evaluatePayload(payload);
      const record: AssessmentRecord = {
        id: makeId(),
        label,
        createdAt: new Date().toISOString(),
        result,
        request: payload,
      };
      onAssessment(record);
      return record;
    } catch (err) {
      throw err instanceof Error ? err : new Error("Variant evaluation failed.");
    }
  }

  async function runModified() {
    if (!selected) return;
    setRunning(true);
    setError(null);
    setNotice(null);
    try {
      const payload = await resolvePayload(selected);
      if (!activeFeature || !payload.applicant_data) throw new Error("Select a feature to modify.");
      const application = { ...payload.applicant_data };
      application[activeFeature.name] =
        activeFeature.type === "numeric" ? Number(modValue) : modValue || "MISSING";
      const modified = await runVariant(
        {
          ...payload,
          applicant_data: application,
          transaction_history: applyHistoryOperation(historyOperation, payload.transaction_history, dpdValue),
        },
        deriveAssessmentLabel(`Modified ${activeFeature.name}`, selected.label),
      );
      if (modified) {
        setLeftId(selected.id);
        setRightId(modified.id);
        setTab("compare");
        setNotice("Controlled variant completed. Compare the outputs below; this is not a causal claim.");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Modified experiment failed.");
    } finally {
      setRunning(false);
    }
  }

  async function runHistoryContrast() {
    if (!selected) return;
    setRunning(true);
    setError(null);
    setNotice(null);
    try {
      const payload = await resolvePayload(selected);
      if (!hasUsableHistory(payload.transaction_history)) {
        throw new Error("Select an assessment with transaction history; both branches would otherwise be no-history.");
      }
      const baseLabel = compactAssessmentLabel(selected.label);
      const withHistory = await runVariant({ ...payload }, `With history · ${baseLabel}`);
      const withoutHistory = await runVariant(
        { ...payload, transaction_history: null },
        `Without history · ${baseLabel}`,
      );
      if (withHistory && withoutHistory) {
        setLeftId(withoutHistory.id);
        setRightId(withHistory.id);
        setTab("compare");
        setNotice("Both branches ran through the real workflow. Only the supplied history changed.");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "History contrast failed.");
    } finally {
      setRunning(false);
    }
  }

  async function runScenarioComparison(id: string) {
    setRunning(true);
    setError(null);
    try {
      const result = await api.evaluateScenario(id);
      const record: AssessmentRecord = {
        id: makeId(),
        label: `Demo ${id}`,
        createdAt: new Date().toISOString(),
        result,
        request: { applicant_id: scenarios.find((item) => item.id === id)?.applicant_id, source_label: id },
      };
      onAssessment(record);
      setNotice(`Assessment for ${id} was added to experiment history.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Scenario evaluation failed.");
    } finally {
      setRunning(false);
    }
  }

  const sensitivityData = useMemo(
    () => buildSensitivityData(selectedProbability),
    [selectedProbability],
  );

  return (
    <div>
      <PageIntro
        index="04"
        title="Controlled experiments on the same preserved pipeline"
        description="Duplicate an assessment, change one input, and rerun the real workflow. Comparisons show differences in model outputs; they do not establish causal effects or change the frozen production threshold."
        aside={<span className="tag">{assessments.length} stored assessment{assessments.length === 1 ? "" : "s"}</span>}
      />

      <Tabs
        items={[
          { key: "compare", label: "Scenario comparison" },
          { key: "modify", label: "Modify & rerun" },
          { key: "threshold", label: "Threshold playground" },
          { key: "history", label: "Experiment history" },
        ]}
        value={tab}
        onChange={setTab}
      />

      {(error || notice) && (
        <div className="mt-6 space-y-3">
          {error && <StateNote kind="error">{error}</StateNote>}
          {notice && <StateNote kind="success">{notice}</StateNote>}
        </div>
      )}

      <div className="pt-7">
        {tab === "compare" && (
          <div className="space-y-6">
            {assessments.length < 2 ? (
              <>
                <EmptyState title="At least two assessments are needed">
                  Run preserved scenarios or assessments from the Assess workspace, then compare them here.
                </EmptyState>
                <Panel eyebrow="Quick runs" title="Evaluate preserved applicants">
                  <div className="flex flex-wrap gap-2">
                    {scenarios.map((scenario) => (
                      <button key={scenario.id} type="button" className="btn" onClick={() => void runScenarioComparison(scenario.id)} disabled={running}>
                        <Play className="size-3.5" /> {scenario.id}
                      </button>
                    ))}
                  </div>
                </Panel>
              </>
            ) : (
              <>
                <Panel eyebrow="Side by side" title="Real outputs from two executions">
                  <div className="mb-5 grid gap-4 sm:grid-cols-2">
                    <label>
                      <span className="label">Baseline</span>
                      <select className="input" value={leftId} onChange={(event) => setLeftId(event.target.value)}>
                        {assessments.map((item) => <option key={item.id} value={item.id} title={item.label}>{compactAssessmentLabel(item.label)} · {formatPercent(probability(item.result), 2)}</option>)}
                      </select>
                    </label>
                    <label>
                      <span className="label">Variant</span>
                      <select className="input" value={rightId} onChange={(event) => setRightId(event.target.value)}>
                        {assessments.map((item) => <option key={item.id} value={item.id} title={item.label}>{compactAssessmentLabel(item.label)} · {formatPercent(probability(item.result), 2)}</option>)}
                      </select>
                    </label>
                  </div>
                  <div className="overflow-x-auto border border-[var(--line)]">
                    <table className="data-table">
                      <thead><tr><th>Output</th><th>{left ? compactAssessmentLabel(left.label) : "Baseline"}</th><th>{right ? compactAssessmentLabel(right.label) : "Variant"}</th><th>Δ (pp)</th></tr></thead>
                      <tbody>
                        {comparisonRows.map((row) => (
                          <tr key={String(row[0])}>
                            <td>{row[0]}</td><td className="mono">{row[1]}</td><td className="mono">{row[2]}</td><td className="mono">{row[3]}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Panel>
                <Panel eyebrow="Interpretation" title="What this comparison can and cannot say">
                  <p className="muted text-sm leading-relaxed">
                    Both rows were produced by the same frozen artifacts and coordinator. If inputs differ in more
                    than one field, the difference is descriptive rather than attributable. The policy recommendation
                    stays a separate educational layer.
                  </p>
                  <div className="mt-5 flex flex-wrap gap-2">
                    <button type="button" className="btn" onClick={() => setTab("modify")}>
                      <GitCompareArrows className="size-3.5" /> Create a controlled variant
                    </button>
                    <button type="button" className="btn" onClick={() => onNavigate("assistant")}>
                      Ask the assistant about this snapshot <ArrowRight className="size-3.5" />
                    </button>
                  </div>
                </Panel>
              </>
            )}
          </div>
        )}

        {tab === "modify" && (
          <div className="grid gap-6 xl:grid-cols-[340px_minmax(0,1fr)]">
            <Panel eyebrow="Source snapshot" title="Duplicate one assessment">
              {!selected ? (
                <EmptyState title="No assessment available">Run one in Assess or evaluate a preserved scenario.</EmptyState>
              ) : (
                <>
                  <label className="block">
                    <span className="label">Assessment</span>
                    <select className="input" value={selectedId} onChange={(event) => setSelectedId(event.target.value)}>
                      {assessments.map((item) => <option key={item.id} value={item.id} title={item.label}>{compactAssessmentLabel(item.label)}</option>)}
                    </select>
                  </label>
                  <div className="mt-5 space-y-3">
                    <KeyValue label="Probability" value={formatPercent(probability(selected.result), 4)} />
                    <KeyValue label="History status" value={String(selected.result.transaction_assessment.status ?? "—")} />
                    <KeyValue label="Recommendation" value={recommendationLabel(selected.result.business_recommendation.recommendation)} mono={false} />
                  </div>
                  <div className="mt-5 flex flex-wrap gap-2">
                    {scenarios.map((scenario) => (
                      <button key={scenario.id} type="button" className="btn" onClick={() => void runScenarioComparison(scenario.id)} disabled={running}>
                        + {scenario.id}
                      </button>
                    ))}
                  </div>
                </>
              )}
            </Panel>

            <div className="space-y-6">
              <Panel eyebrow="One-field modification" title="Change a profile input and rerun">
                <div className="grid gap-4 sm:grid-cols-[minmax(0,1fr)_minmax(180px,0.5fr)]">
                  <Field label="Exact profile feature">
                    <select className="input input-mono" value={modFeature} onChange={(event) => {
                      setModFeature(event.target.value);
                      const feature = catalog?.profile.features.find((item) => item.name === event.target.value);
                      setModValue(String(feature?.median ?? feature?.categories?.[0] ?? ""));
                    }}>
                      {(catalog?.profile.features ?? []).map((feature) => <option key={feature.name} value={feature.name}>{feature.name}</option>)}
                    </select>
                  </Field>
                  <Field label="Replacement value">
                    {activeFeature?.type === "categorical" ? (
                      <select className="input input-mono" value={modValue} onChange={(event) => setModValue(event.target.value)}>
                        <option value="MISSING">MISSING</option>
                        {(activeFeature.categories ?? []).map((category) => <option key={String(category)} value={String(category)}>{String(category)}</option>)}
                      </select>
                    ) : (
                      <input className="input input-mono" type="number" step="any" value={modValue} onChange={(event) => setModValue(event.target.value)} />
                    )}
                  </Field>
                </div>
                {activeFeature && <p className="muted mt-3 text-xs leading-relaxed">{activeFeature.description}</p>}
                <button type="button" className="btn btn-primary mt-5" onClick={() => void runModified()} disabled={running || !selected || !activeFeature}>
                  <FlaskConical className="size-3.5" /> Run controlled variant
                </button>
              </Panel>

              <Panel eyebrow="History modification" title="Compare with and without transaction evidence">
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="History operation">
                    <select className="input" value={historyOperation} onChange={(event) => setHistoryOperation(event.target.value as HistoryOperation)}>
                      <option value="none">Keep original history</option>
                      <option value="drop_last">Drop most recent month</option>
                      <option value="append_copy">Duplicate oldest month</option>
                      <option value="set_dpd">Set all DPD values</option>
                      <option value="remove_all">Remove transaction evidence from variant</option>
                    </select>
                  </Field>
                  {historyOperation === "set_dpd" && (
                    <Field label="DPD value"><input className="input input-mono" type="number" min={0} value={dpdValue} onChange={(event) => setDpdValue(Number(event.target.value))} /></Field>
                  )}
                </div>
                <div className="mt-5 flex flex-wrap gap-2">
                  <button type="button" className="btn" onClick={() => void runModified()} disabled={running || !selected}>
                    <Split className="size-3.5" /> Run modified-history variant
                  </button>
                  <button type="button" className="btn btn-primary" onClick={() => void runHistoryContrast()} disabled={running || !selected}>
                    Run with / without history pair
                  </button>
                </div>
                <p className="muted mt-4 text-xs leading-relaxed">
                  The no-history run uses the documented coordinator branch. It is not treated as a zero-risk
                  transaction prediction.
                </p>
              </Panel>
            </div>
          </div>
        )}

        {tab === "threshold" && (
          <div className="space-y-6">
            <Panel eyebrow="Hypothetical only" title="Threshold playground">
              {!selected ? (
                <EmptyState title="Select an assessment first">Choose a stored result to explore its saved probability.</EmptyState>
              ) : (
                <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
                  <div>
                    <label className="block">
                      <span className="label">Assessment</span>
                      <select className="input" value={selectedId} onChange={(event) => setSelectedId(event.target.value)}>
                        {assessments.map((item) => <option key={item.id} value={item.id} title={item.label}>{compactAssessmentLabel(item.label)}</option>)}
                      </select>
                    </label>
                    <div className="mt-6">
                      <label className="block">
                        <span className="label">Hypothetical threshold · {formatNumber(threshold, 3)}</span>
                        <input className="w-full accent-[var(--accent)]" type="range" min={0} max={1} step={0.001} value={threshold} onChange={(event) => setThreshold(clamp01(Number(event.target.value)))} />
                      </label>
                      <div className="mono mt-2 flex justify-between text-[10px] text-[var(--muted)]"><span>0.000</span><span>0.500</span><span>1.000</span></div>
                    </div>
                    <div className="mt-5">
                      <label className="block">
                        <span className="label">Sensitivity chart scale</span>
                        <select className="input mt-2" value={chartScale} onChange={(event) => setChartScale(event.target.value as ChartScale)}>
                          <option value="full">Full range · 0 to 1</option>
                          <option value="detail">Detail · ±0.10 around saved probability</option>
                        </select>
                      </label>
                    </div>
                    <div className="soft-note mt-6">
                      This threshold is applied only to the saved probability shown here. The production threshold,
                      model classification, and policy recommendation in the stored snapshot remain unchanged.
                    </div>
                  </div>
                  <div className="space-y-4">
                    <KeyValue label="Saved probability" value={formatPercent(selectedProbability, 6)} />
                    <KeyValue label="Frozen threshold" value={formatNumber(selected.result.final_decision.threshold, 6)} />
                    <KeyValue label="Saved model class" value={String(selected.result.final_decision.risk_label ?? "—")} mono={false} />
                    <KeyValue label="Hypothetical class" value={selectedProbability === null ? "unavailable" : probabilityClass(selectedProbability, threshold) === 1 ? "High risk (1)" : "Low risk (0)"} mono={false} />
                    <KeyValue label="Educational policy at hypothetical τ" value={recommendationLabel(hypotheticalRecommendation)} mono={false} />
                    <KeyValue label="Policy in snapshot (unchanged)" value={recommendationLabel(selected.result.business_recommendation.recommendation)} mono={false} />
                    {config && (
                      <div className="border-t border-[var(--line)] pt-4">
                        <p className="label">Educational margin reference</p>
                        <p className="mono mt-2 text-[11px]">
                          approve ≤ τ − {config.policy.approve_margin} · reject ≥ τ + {config.policy.reject_margin}
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </Panel>

            {selected && selectedProbability !== null && (
              <Panel eyebrow="Sensitivity" title="How one probability maps across thresholds">
                <p className="muted mb-5 text-xs leading-relaxed">
                  This is a deterministic step function over an existing output, not new model inference. The flip
                  point is the saved probability itself. Dashed = frozen threshold; solid = hypothetical threshold.
                </p>
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={sensitivityData} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
                      <CartesianGrid stroke="var(--line)" />
                      <XAxis
                        type="number"
                        dataKey="threshold"
                        domain={chartDomain}
                        allowDataOverflow
                        tickFormatter={(value: number) => value.toFixed(chartScale === "detail" ? 3 : 1)}
                      />
                      <YAxis domain={[0, 1]} ticks={[0, 1]} />
                      <Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)" }} />
                      {selected.result.final_decision.threshold !== null && selected.result.final_decision.threshold !== undefined && (
                        <ReferenceLine x={selected.result.final_decision.threshold} stroke="var(--warning)" strokeDasharray="4 3" />
                      )}
                      <ReferenceLine x={threshold} stroke="var(--accent)" />
                      <Line type="stepAfter" dataKey="predictedClass" stroke="var(--accent)" dot={false} strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </Panel>
            )}
          </div>
        )}

        {tab === "history" && (
          <div className="space-y-6">
            {detail && (
              <Panel
                eyebrow="Assessment detail"
                title={compactAssessmentLabel(detail.label)}
                action={
                  <button
                    type="button"
                    className="btn px-2 py-1 text-[10px]"
                    onClick={() => setDetailId("")}
                  >
                    Close
                  </button>
                }
              >
                <div className="grid gap-3 sm:grid-cols-2">
                  <KeyValue label="Saved probability" value={formatPercent(probability(detail.result), 6)} />
                  <KeyValue label="Frozen threshold" value={formatNumber(detail.result.final_decision.threshold, 6)} />
                  <KeyValue label="Model class" value={String(detail.result.final_decision.risk_label ?? "—")} mono={false} />
                  <KeyValue label="Policy" value={recommendationLabel(detail.result.business_recommendation.recommendation)} mono={false} />
                </div>
                <p className="muted mt-5 text-xs">This detail view is read-only. Close returns to the session log.</p>
              </Panel>
            )}
            <Panel eyebrow="Session record" title="Experiments run in this session">
              {assessments.length === 0 ? (
                <EmptyState title="No experiments yet">Run an assessment or preserved scenario to populate this log.</EmptyState>
              ) : (
                <div className="overflow-x-auto border border-[var(--line)]">
                  <table className="data-table">
                    <thead><tr><th>Time</th><th>Label</th><th>Probability</th><th>Class</th><th>Recommendation</th><th /></tr></thead>
                    <tbody>
                      {assessments.map((item) => (
                        <tr key={item.id}>
                          <td className="mono text-[10px]">{new Date(item.createdAt).toLocaleTimeString()}</td>
                          <td title={item.label}>{compactAssessmentLabel(item.label)}</td>
                          <td className="mono">{formatPercent(probability(item.result), 4)}</td>
                          <td>{String(item.result.final_decision.risk_label ?? "—")}</td>
                          <td>{recommendationLabel(item.result.business_recommendation.recommendation)}</td>
                          <td className="flex gap-1">
                            <button type="button" className="btn px-2 py-1 text-[10px]" onClick={() => { setSelectedId(item.id); setDetailId(item.id); }}>Explore</button>
                            <button type="button" className="btn px-2 py-1 text-[10px]" onClick={() => { setSelectedId(item.id); setTab("modify"); }}>Clone</button>
                            <button type="button" className="btn px-2 py-1 text-[10px]" onClick={() => {
                              if (window.confirm("Remove this assessment from experiment history?")) {
                                onRemoveAssessment(item.id);
                                if (detailId === item.id) setDetailId("");
                              }
                            }}>Remove</button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              <div className="mt-5 space-y-3">
                <button type="button" className="btn" onClick={() => setTab("compare")}>Open comparison view</button>
                {assessments.length > 0 && !confirmClear && (
                  <button type="button" className="btn" onClick={() => setConfirmClear(true)}>Clear all experiment history</button>
                )}
                {confirmClear && (
                  <StateNote kind="error" title="Clear all experiment history?">
                    This removes every stored assessment in this browser session. It does not change any saved model artifact.
                    <div className="mt-3 flex gap-2">
                      <button type="button" className="btn" onClick={() => {
                        onClearAssessments();
                        setDetailId("");
                        setConfirmClear(false);
                      }}>Confirm clear</button>
                      <button type="button" className="btn" onClick={() => setConfirmClear(false)}>Cancel</button>
                    </div>
                  </StateNote>
                )}
              </div>
            </Panel>
          </div>
        )}
      </div>
    </div>
  );
}
