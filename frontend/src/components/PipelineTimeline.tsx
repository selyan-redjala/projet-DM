import { motion } from "framer-motion";
import { Check, CircleSlash, FileCheck2, Fingerprint, GitMerge, ScanLine } from "lucide-react";

interface PipelineTimelineProps {
  statuses: Record<string, string>;
  running: boolean;
}

const STAGES = [
  { key: "application_validation", label: "Intake", icon: FileCheck2 },
  { key: "profile_agent", label: "Profile RF", icon: Fingerprint },
  { key: "transaction_agent", label: "Transaction GRU", icon: ScanLine },
  { key: "decision_agent", label: "Decision LR", icon: GitMerge },
] as const;

function stageState(status: string | undefined, running: boolean) {
  if (!status && running) return "running";
  if (status === "predicted" || status === "valid" || status === "valid_with_warnings") return "done";
  if (status === "no_history") return "alternate";
  return "attention";
}

export default function PipelineTimeline({ statuses, running }: PipelineTimelineProps) {
  return (
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      {STAGES.map((stage, index) => {
        const Icon = stage.icon;
        const state = stageState(statuses[stage.key], running);
        const tone =
          state === "done"
            ? "border-teal-300/30 bg-teal-300/10 text-teal-200"
            : state === "alternate"
              ? "border-sky-300/30 bg-sky-300/10 text-sky-200"
              : state === "running"
                ? "border-violet-300/30 bg-violet-300/10 text-violet-200"
                : "border-amber-300/25 bg-amber-300/10 text-amber-100";
        return (
          <motion.div
            key={stage.key}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.07 }}
            className="panel-soft relative overflow-hidden rounded-2xl p-4"
          >
            <div className="flex items-start justify-between">
              <div className={`grid size-9 place-items-center rounded-xl border ${tone}`}>
                <Icon className="size-4" />
              </div>
              <span className="text-[10px] uppercase tracking-[0.18em] text-slate-600">
                0{index + 1}
              </span>
            </div>
            <p className="mt-4 text-sm font-medium text-slate-100">{stage.label}</p>
            <p className={`mt-1 text-xs capitalize ${tone.split(" ").at(-1)}`}>
              {statuses[stage.key]?.replaceAll("_", " ") ?? (running ? "running…" : "waiting")}
            </p>
            {state === "done" && (
              <Check className="absolute right-4 top-9 size-3 text-teal-300" />
            )}
            {state === "attention" && statuses[stage.key] && (
              <CircleSlash className="absolute right-4 top-9 size-3 text-amber-200" />
            )}
          </motion.div>
        );
      })}
    </div>
  );
}
