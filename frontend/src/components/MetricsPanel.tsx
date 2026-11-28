import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { MetricsResponse } from "../types";
import { formatNumber } from "../utils";

interface MetricsPanelProps {
  metrics: MetricsResponse | null;
}

const COLORS = ["#5eead4", "#7dd3fc", "#c4b5fd"];

export default function MetricsPanel({ metrics }: MetricsPanelProps) {
  if (!metrics) {
    return <div className="panel rounded-3xl p-6 text-sm text-slate-500">Loading saved metrics…</div>;
  }

  const chartData = [
    {
      name: "Transaction GRU",
      pr_auc: metrics.transaction.test.pr_auc,
      roc_auc: metrics.transaction.test.roc_auc,
      f1: metrics.transaction.test.f1_score,
    },
    {
      name: "Profile RF",
      pr_auc: metrics.profile.test.pr_auc,
      roc_auc: metrics.profile.test.roc_auc,
      f1: metrics.profile.test.f1_score,
    },
    {
      name: "Decision LR",
      pr_auc: metrics.decision.test.pr_auc,
      roc_auc: metrics.decision.test.roc_auc,
      f1: metrics.decision.test.f1_score,
    },
  ];

  const rows = [
    { agent: "Transaction GRU", block: metrics.transaction },
    { agent: "Profile RF", block: metrics.profile },
    { agent: "Decision LR", block: metrics.decision },
  ];

  return (
    <div className="space-y-6">
      <div className="panel rounded-3xl p-6">
        <p className="text-[11px] uppercase tracking-[0.2em] text-slate-500">
          Held-out test discrimination
        </p>
        <h3 className="mt-2 text-lg font-semibold text-white">
          PR-AUC, ROC-AUC and F1 from saved evaluation artifacts
        </h3>
        <div className="mt-6 h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 8, right: 8, bottom: 8, left: -18 }}>
              <CartesianGrid stroke="rgba(148,163,184,0.12)" vertical={false} />
              <XAxis dataKey="name" tickLine={false} axisLine={false} interval={0} />
              <YAxis domain={[0, 1]} tickLine={false} axisLine={false} />
              <Tooltip cursor={{ fill: "rgba(148,163,184,0.06)" }} />
              <Bar dataKey="pr_auc" name="PR-AUC" fill={COLORS[0]} radius={[6, 6, 0, 0]} />
              <Bar dataKey="roc_auc" name="ROC-AUC" fill={COLORS[1]} radius={[6, 6, 0, 0]} />
              <Bar dataKey="f1" name="F1" fill={COLORS[2]} radius={[6, 6, 0, 0]}>
                {chartData.map((_entry, index) => (
                  <Cell key={index} fill={COLORS[2]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="panel overflow-hidden rounded-3xl">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="bg-white/5 text-[11px] uppercase tracking-widest text-slate-500">
              <tr>
                <th className="px-6 py-4">Agent</th>
                <th className="px-6 py-4">Threshold</th>
                <th className="px-6 py-4">PR-AUC</th>
                <th className="px-6 py-4">ROC-AUC</th>
                <th className="px-6 py-4">Precision @ τ</th>
                <th className="px-6 py-4">Recall @ τ</th>
                <th className="px-6 py-4">F1</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {rows.map(({ agent, block }) => (
                <tr key={agent} className="text-slate-300">
                  <td className="px-6 py-4 font-medium text-white">{agent}</td>
                  <td className="mono px-6 py-4">{formatNumber(block.threshold, 6)}</td>
                  <td className="mono px-6 py-4">{formatNumber(block.test.pr_auc)}</td>
                  <td className="mono px-6 py-4">{formatNumber(block.test.roc_auc)}</td>
                  <td className="mono px-6 py-4">{formatNumber(block.test.precision)}</td>
                  <td className="mono px-6 py-4">{formatNumber(block.test.recall)}</td>
                  <td className="mono px-6 py-4">{formatNumber(block.test.f1_score)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <p className="text-xs text-slate-600">
        Values are read directly from the saved JSON evaluation files. No metric is recomputed or invented in the interface.
        Transaction precision and recall are the saved values at the frozen threshold; AUC values are threshold-independent.
      </p>
    </div>
  );
}
