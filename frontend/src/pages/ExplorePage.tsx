import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PageIntro, Panel, StateNote, Tabs } from "../components/ui";
import type { CatalogResponse, JsonRecord } from "../types";
import { formatNumber, formatPercent } from "../utils";

type ExploreTab = "observatory" | "evidence" | "importance" | "threshold";

const MODEL_KEYS = ["profile", "transaction", "decision"] as const;

function value(record: JsonRecord | undefined, key: string): number | null {
  const raw = record?.[key];
  return typeof raw === "number" && Number.isFinite(raw) ? raw : null;
}

export default function ExplorePage({ catalog }: { catalog: CatalogResponse | null }) {
  const [tab, setTab] = useState<ExploreTab>("observatory");
  const [curveMetric, setCurveMetric] = useState<"precision" | "recall" | "f1_score">("f1_score");
  const [importanceMetric, setImportanceMetric] = useState<"mdi_importance" | "perm_importance_mean">("mdi_importance");
  const [importanceCount, setImportanceCount] = useState(15);

  if (!catalog) {
    return (
      <div>
        <PageIntro index="03" title="Model Observatory" description="Saved evaluation evidence is still loading." />
        <StateNote kind="loading">Waiting for the artifact catalog.</StateNote>
      </div>
    );
  }

  const importance = [...catalog.feature_importance]
    .sort((a, b) => b[importanceMetric] - a[importanceMetric])
    .slice(0, importanceCount)
    .map((row) => ({ ...row, shortName: row.feature.replace(/^num__|^cat__/, "").slice(0, 24) }));

  const thresholdCurve = catalog.threshold_curve.map((point) => ({
    threshold: point.threshold,
    precision: point.precision,
    recall: point.recall,
    f1_score: point.f1_score,
  }));

  return (
    <div>
      <PageIntro
        index="03"
        title="Inspect the evidence, not a reconstructed story"
        description="The observatory reads saved test and validation artifacts. Confusion matrices, feature importance and the validation threshold curve come from files produced by the original training workflow. Where curve samples were not saved, the interface says so."
        aside={<span className="tag tag-accent">artifacts read-only</span>}
      />

      <Tabs
        items={[
          { key: "observatory", label: "Observatory" },
          { key: "evidence", label: "Evaluation evidence" },
          { key: "importance", label: "Feature importance" },
          { key: "threshold", label: "Threshold surface" },
        ]}
        value={tab}
        onChange={setTab}
      />

      <div className="pt-7">
        {tab === "observatory" && (
          <div className="space-y-6">
            <div className="grid gap-4 lg:grid-cols-3">
              {MODEL_KEYS.map((key) => {
                const block = catalog.metrics[key];
                return (
                  <Panel key={key} eyebrow={block.label} title="Held-out test metrics">
                    <div className="space-y-3">
                      {[
                        ["PR-AUC", value(block.test, "pr_auc")],
                        ["ROC-AUC", value(block.test, "roc_auc")],
                        ["F1 at frozen τ", value(block.test, "f1_score")],
                        ["Precision at frozen τ", value(block.test, "precision")],
                        ["Recall at frozen τ", value(block.test, "recall")],
                        ["Accuracy at frozen τ", value(block.test, "accuracy")],
                        ...(key === "transaction"
                          ? [
                              ["Precision @ Keras 0.50", value(block.test, "precision_at_default_05")],
                              ["Recall @ Keras 0.50", value(block.test, "recall_at_default_05")],
                            ]
                          : []),
                      ].map(([label, number]) => (
                        <div key={String(label)} className="flex items-center justify-between gap-3 border-b border-[var(--line)] pb-2">
                          <span className="muted text-xs">{label}</span>
                          <span className="number-strip text-sm">{formatNumber(number as number | null, 4)}</span>
                        </div>
                      ))}
                    </div>
                    <div className="mt-5 flex items-center justify-between gap-3">
                      <span className="tag">n = {block.test_applicants.toLocaleString()}</span>
                      <span className="mono text-[10px] text-[var(--muted)]">τ {formatNumber(value(block.test, "threshold") ?? (key === "decision" ? catalog.decision.threshold : catalog.profile.threshold), 6)}</span>
                    </div>
                  </Panel>
                );
              })}
            </div>

            <Panel eyebrow="Interpretation guardrails" title="Do not read these models as a leaderboard">
              <div className="grid gap-4 md:grid-cols-2">
                {Object.entries(catalog.metrics.notes).map(([key, note]) => (
                  <div key={key} className="border-l-2 border-[var(--warning)] pl-4">
                    <p className="eyebrow">{key.replaceAll("_", " ")}</p>
                    <p className="muted mt-2 text-xs leading-relaxed">{note}</p>
                  </div>
                ))}
              </div>
              <div className="soft-note mt-6">
                PR-AUC and ROC-AUC are threshold-independent saved scalar metrics. ROC and PR curve point sets were
                not saved, so this workspace does not draw those curves.
              </div>
            </Panel>
          </div>
        )}

        {tab === "evidence" && (
          <div className="space-y-6">
            <div className="grid gap-6 lg:grid-cols-3">
              {MODEL_KEYS.map((key) => (
                <Panel key={key} eyebrow={catalog.metrics[key].label} title="Saved confusion matrix">
                  <p className="muted mb-4 text-[11px]">Test split · positive class = default (1)</p>
                  {(() => {
                    const matrix = catalog.metrics[key].test.confusion_matrix;
                    return (
                      <table className="data-table">
                        <thead><tr><th /><th>Pred 0</th><th>Pred 1</th></tr></thead>
                        <tbody>
                          {Array.isArray(matrix) && matrix.length === 2 ? matrix.map((row: unknown, rowIndex: number) => (
                            <tr key={rowIndex}>
                              <th className="text-left">Actual {rowIndex}</th>
                              {(row as number[]).map((cell, cellIndex) => (
                                <td key={cellIndex} className="number-strip">{Number(cell).toLocaleString()}</td>
                              ))}
                            </tr>
                          )) : <tr><td colSpan={3}>No saved matrix.</td></tr>}
                        </tbody>
                      </table>
                    );
                  })()}
                </Panel>
              ))}
            </div>

            <Panel eyebrow="Threshold comparison" title="Why 0.5 is not the operating point">
              <div className="grid gap-6 md:grid-cols-2">
                <div>
                  <p className="eyebrow">Decision LR · frozen threshold</p>
                  <div className="mono mt-3 space-y-2 text-xs">
                    <div className="flex justify-between"><span>threshold</span><span>{formatNumber(value(catalog.metrics.decision.test, "threshold") ?? catalog.decision.threshold, 6)}</span></div>
                    <div className="flex justify-between"><span>precision</span><span>{formatNumber(value(catalog.metrics.decision.test, "precision"), 4)}</span></div>
                    <div className="flex justify-between"><span>recall</span><span>{formatNumber(value(catalog.metrics.decision.test, "recall"), 4)}</span></div>
                    <div className="flex justify-between"><span>F1</span><span>{formatNumber(value(catalog.metrics.decision.test, "f1_score"), 4)}</span></div>
                    <div className="flex justify-between"><span>positive rate</span><span>{formatPercent(value(catalog.metrics.decision.test, "positive_rate"), 2)}</span></div>
                  </div>
                </div>
                <div>
                  <p className="eyebrow">Decision LR · default 0.5</p>
                  <div className="mono mt-3 space-y-2 text-xs">
                    <div className="flex justify-between"><span>threshold</span><span>0.500000</span></div>
                    <div className="flex justify-between"><span>precision</span><span>{formatNumber(value(catalog.metrics.decision_at_default_05, "precision"), 4)}</span></div>
                    <div className="flex justify-between"><span>recall</span><span>{formatNumber(value(catalog.metrics.decision_at_default_05, "recall"), 4)}</span></div>
                    <div className="flex justify-between"><span>F1</span><span>{formatNumber(value(catalog.metrics.decision_at_default_05, "f1_score"), 4)}</span></div>
                    <div className="flex justify-between"><span>accuracy</span><span>{formatNumber(value(catalog.metrics.decision_at_default_05, "accuracy"), 4)}</span></div>
                  </div>
                </div>
              </div>
              <p className="muted mt-5 text-xs leading-relaxed">
                The 0.5 row is shown to document the no-default behavior: high accuracy is produced by mostly
                predicting the majority class. It is not the selected operating point.
              </p>
            </Panel>

            <Panel eyebrow="Frozen decision model" title="Exact input order and saved coefficients">
              <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(280px,0.6fr)]">
                <div>
                  <p className="label">Feature order</p>
                  <div className="mono mt-2 flex flex-wrap gap-2">
                    {catalog.decision.feature_order.map((feature, index) => (
                      <span key={feature} className="tag">{index}: {feature}</span>
                    ))}
                  </div>
                  <p className="muted mt-4 text-xs leading-relaxed">
                    Imputation and scaling metadata are read from the saved preprocessing summary. Coefficients are
                    shown only when the fitted pipeline loads successfully.
                  </p>
                </div>
                <div>
                  <p className="label">Coefficients</p>
                  {catalog.decision.coefficients_available && catalog.decision.coefficients ? (
                    <pre className="mono mt-2 text-[11px] leading-relaxed">
                      {catalog.decision.coefficients.map((coef, index) => (
                        <div key={index} className="flex justify-between gap-4">
                          <span>{catalog.decision.feature_order[index] ?? index}</span>
                          <span>{formatNumber(coef, 5)}</span>
                        </div>
                      ))}
                      <div className="mt-2 flex justify-between gap-4 border-t border-[var(--line)] pt-2"><span>intercept</span><span>{formatNumber(catalog.decision.intercept, 5)}</span></div>
                    </pre>
                  ) : (
                    <p className="muted text-xs">Coefficients were not available from the fitted artifact.</p>
                  )}
                </div>
              </div>
            </Panel>
          </div>
        )}

        {tab === "importance" && (
          <Panel
            eyebrow="Saved CSV artifact"
            title="Profile Random Forest importance"
            action={
              <div className="flex flex-wrap gap-2">
                <select className="input w-auto" value={importanceMetric} onChange={(event) => setImportanceMetric(event.target.value as typeof importanceMetric)}>
                  <option value="mdi_importance">Mean decrease in impurity</option>
                  <option value="perm_importance_mean">Permutation importance</option>
                </select>
                <select className="input w-auto" value={importanceCount} onChange={(event) => setImportanceCount(Number(event.target.value))}>
                  <option value={10}>Top 10</option>
                  <option value={15}>Top 15</option>
                  <option value={25}>Top 25</option>
                  <option value={40}>Top 40</option>
                </select>
              </div>
            }
          >
            {importance.length === 0 ? (
              <StateNote kind="info">No saved feature-importance artifact is available.</StateNote>
            ) : (
              <>
                <p className="muted mb-5 text-xs leading-relaxed">
                  Values are read from the original importance CSV. Names are transformed model features, not raw
                  applicant columns. Permutation importance may be negative.
                </p>
                <div className="chart-frame">
                  <div className="h-[520px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={importance} layout="vertical" margin={{ top: 4, right: 24, bottom: 8, left: 4 }}>
                        <CartesianGrid stroke="var(--line)" horizontal={false} />
                        <XAxis
                          type="number"
                          label={{
                            value: importanceMetric === "mdi_importance" ? "Mean decrease in impurity" : "Permutation importance (mean)",
                            position: "insideBottom",
                            offset: -4,
                            style: { fill: "var(--muted)", fontSize: 11 },
                          }}
                        />
                        <YAxis type="category" dataKey="shortName" width={132} />
                        <Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", color: "var(--ink)" }} />
                        <Bar
                          dataKey={importanceMetric}
                          name={importanceMetric === "mdi_importance" ? "MDI" : "Permutation mean"}
                          fill="var(--accent)"
                          radius={[0, 4, 4, 0]}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <p className="chart-caption">Horizontal scale is the selected saved importance statistic. Negative permutation values are retained.</p>
                </div>
                <div className="mt-5 overflow-x-auto border border-[var(--line)]">
                  <table className="data-table">
                    <thead><tr><th>Transformed feature</th><th>MDI</th><th>Permutation mean</th><th>Permutation std</th></tr></thead>
                    <tbody>
                      {importance.slice(0, 10).map((row) => (
                        <tr key={row.feature}>
                          <td className="mono">{row.feature}</td>
                          <td className="mono">{formatNumber(row.mdi_importance, 6)}</td>
                          <td className="mono">{formatNumber(row.perm_importance_mean, 6)}</td>
                          <td className="mono">{formatNumber(row.perm_importance_std, 6)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </Panel>
        )}

        {tab === "threshold" && (
          <Panel
            eyebrow="Saved validation curve"
            title="Decision threshold surface"
            action={
              <select className="input w-auto" value={curveMetric} onChange={(event) => setCurveMetric(event.target.value as typeof curveMetric)}>
                <option value="f1_score">F1</option>
                <option value="precision">Precision</option>
                <option value="recall">Recall</option>
              </select>
            }
          >
            {thresholdCurve.length === 0 ? (
              <StateNote kind="info">No saved threshold curve is available.</StateNote>
            ) : (
              <>
                <p className="muted mb-5 text-xs leading-relaxed">
                  {thresholdCurve.length} validation points from the saved CSV. The vertical rule marks the frozen
                  threshold selected before test evaluation. This is a saved curve, not one reconstructed from
                  headline metrics.
                </p>
                <div className="chart-frame">
                  <div className="h-[460px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={thresholdCurve} margin={{ top: 8, right: 24, bottom: 16, left: 4 }}>
                        <CartesianGrid stroke="var(--line)" />
                        <XAxis
                          dataKey="threshold"
                          domain={["dataMin", "dataMax"]}
                          tickFormatter={(value: number) => value.toFixed(2)}
                          label={{ value: "Decision threshold", position: "insideBottom", offset: -8, style: { fill: "var(--muted)", fontSize: 11 } }}
                        />
                        <YAxis
                          domain={[0, 1]}
                          label={{ value: curveMetric === "f1_score" ? "F1" : curveMetric, angle: -90, position: "insideLeft", style: { fill: "var(--muted)", fontSize: 11 } }}
                        />
                        <Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", color: "var(--ink)" }} />
                        <Legend />
                        {catalog.decision.threshold !== null && (
                          <ReferenceLine
                            x={catalog.decision.threshold}
                            stroke="var(--accent)"
                            strokeDasharray="5 4"
                            label={{ value: "frozen τ", fill: "var(--accent)", fontSize: 11, position: "top" }}
                          />
                        )}
                        <Line type="monotone" dataKey={curveMetric} name={curveMetric} stroke="var(--accent)" dot={false} strokeWidth={2} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                  <p className="chart-caption">Saved validation points only. The dashed rule marks the frozen operating point.</p>
                </div>
                <div className="mt-6 grid gap-4 sm:grid-cols-3">
                  <div><p className="label">Frozen threshold</p><p className="mono text-sm">{formatNumber(catalog.decision.threshold, 6)}</p></div>
                  <div><p className="label">Selection rule</p><p className="muted text-xs">{catalog.decision.threshold_rule ?? "saved artifact"}</p></div>
                  <div><p className="label">Curve source</p><p className="mono text-[10px] text-[var(--muted)]">decision_validation_threshold_curve.csv</p></div>
                </div>
              </>
            )}
          </Panel>
        )}
      </div>
    </div>
  );
}
