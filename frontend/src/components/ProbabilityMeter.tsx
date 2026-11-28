import { motion } from "framer-motion";
import { formatPercent, recommendationLabel, recommendationTone, toneClasses } from "../utils";

interface ProbabilityMeterProps {
  probability: number | null | undefined;
  threshold: number | null | undefined;
  recommendation: string | undefined;
}

export default function ProbabilityMeter({
  probability,
  threshold,
  recommendation,
}: ProbabilityMeterProps) {
  const safeProbability = typeof probability === "number" ? probability : null;
  const width = safeProbability === null ? 0 : Math.min(100, Math.max(0, safeProbability * 100));
  const thresholdPosition =
    typeof threshold === "number" ? Math.min(100, Math.max(0, threshold * 100)) : null;

  return (
    <div className="panel rounded-3xl p-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-[11px] uppercase tracking-[0.2em] text-slate-500">
            Final model probability
          </p>
          <p className="mt-3 text-5xl font-semibold tracking-tight text-white">
            {formatPercent(safeProbability)}
          </p>
          <p className="mt-2 text-xs text-slate-500">
            Decision threshold {formatPercent(threshold)}
          </p>
        </div>
        <span
          className={`rounded-full border px-3 py-1.5 text-xs font-medium ${toneClasses(recommendationTone(recommendation))}`}
        >
          {recommendationLabel(recommendation)}
        </span>
      </div>

      <div className="relative mt-8 h-3 rounded-full bg-white/5 ring-1 ring-white/10">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${width}%` }}
          transition={{ duration: 0.8, ease: "easeOut" }}
          className="h-full rounded-full bg-gradient-to-r from-teal-300 via-sky-400 to-violet-400"
        />
        {thresholdPosition !== null && (
          <div
            className="absolute -top-2 h-7 w-px bg-white/70"
            style={{ left: `${thresholdPosition}%` }}
          >
            <span className="absolute -top-5 -translate-x-1/2 whitespace-nowrap text-[10px] text-slate-400">
              threshold
            </span>
          </div>
        )}
      </div>

      <div className="mt-3 flex justify-between text-[10px] uppercase tracking-widest text-slate-600">
        <span>0%</span>
        <span>100%</span>
      </div>
    </div>
  );
}
