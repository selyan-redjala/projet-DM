import { AlertTriangle, LockKeyhole, MessageSquareQuote, Sparkles } from "lucide-react";
import type { ExplanationResult } from "../types";
import StatusBadge from "./StatusBadge";

interface ExplanationCardProps {
  explanation: ExplanationResult | null;
}

export default function ExplanationCard({ explanation }: ExplanationCardProps) {
  return (
    <div className="panel rounded-3xl p-6">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="grid size-9 place-items-center rounded-xl border border-violet-300/25 bg-violet-300/10">
            <MessageSquareQuote className="size-4 text-violet-200" />
          </div>
          <div>
            <p className="text-sm font-medium text-white">Grounded explanation</p>
            <p className="text-xs text-slate-500">Read-only layer</p>
          </div>
        </div>
        {explanation ? <StatusBadge status={explanation.status} /> : null}
      </div>

      {!explanation ? (
        <p className="mt-5 text-sm text-slate-500">Run an assessment to see an explanation.</p>
      ) : (
        <div className="mt-5 space-y-4">
          <p className="text-sm leading-relaxed text-slate-200">{explanation.summary}</p>

          {explanation.observations && explanation.observations.length > 0 && (
            <div>
              <p className="text-[10px] uppercase tracking-[0.18em] text-slate-500">Observations</p>
              <ul className="mt-2 space-y-2">
                {explanation.observations.map((item, index) => (
                  <li key={`${item}-${index}`} className="flex gap-2 text-xs text-slate-300">
                    <Sparkles className="mt-0.5 size-3 shrink-0 text-teal-300" />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {explanation.caveats && explanation.caveats.length > 0 && (
            <div className="rounded-2xl border border-amber-300/15 bg-amber-300/5 p-4">
              <p className="flex items-center gap-2 text-[11px] font-medium text-amber-100">
                <AlertTriangle className="size-3.5" /> Caveats
              </p>
              <ul className="mt-2 space-y-1.5">
                {explanation.caveats.map((item, index) => (
                  <li key={`${item}-${index}`} className="text-xs leading-relaxed text-amber-100/70">
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-[11px] text-slate-400">
            <LockKeyhole className="size-3.5 text-teal-200" />
            Recommendation locked to policy output: {explanation.recommendation ?? "unavailable"}
          </div>
          {explanation.message && (
            <p className="text-[11px] text-slate-600">{explanation.message}</p>
          )}
        </div>
      )}
    </div>
  );
}
