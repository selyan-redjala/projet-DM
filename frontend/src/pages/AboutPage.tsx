import { BookOpenText, CheckCircle2, Cpu, DatabaseZap, GitBranch, LockKeyhole } from "lucide-react";

const SECTIONS = [
  {
    icon: GitBranch,
    title: "Why no LangGraph?",
    body: "The workflow is a fixed sequence with one conditional no-history branch. A deterministic Python coordinator makes that branch, degraded states and tests explicit. Adding LangGraph would add dependency and state-machine complexity without changing the result, so it was evaluated and documented rather than adopted.",
  },
  {
    icon: LockKeyhole,
    title: "Explanation isolation",
    body: "The optional Ollama service receives a frozen JSON snapshot of already-computed outputs. It is instructed to return structured text only. The backend validates the response, forces the policy recommendation back onto the payload, and falls back to a deterministic grounded summary on timeout, malformed output or missing configuration.",
  },
  {
    icon: DatabaseZap,
    title: "Leakage controls",
    body: "Applicant-level splits are preserved from the original notebooks. Profile, Transaction and Decision artifacts were trained on those splits. Demo records are real held-out applicants, and the TARGET column is never read into an API response or shown in the interface.",
  },
  {
    icon: Cpu,
    title: "Preserved artifacts",
    body: "The GRU, Random Forest and Logistic Regression artifacts were not retrained or regenerated. Their saved preprocessing, feature order and thresholds remain authoritative. The platform only wraps them for inference.",
  },
];

const LIMITATIONS = [
  "Policy boundaries are illustrative and configurable, not a validated credit policy.",
  "Model scores are probabilistic research outputs, not explanations of individual causality.",
  "Transaction absence is represented honestly as no_history rather than a zero-risk score.",
  "If a model artifact is unavailable, the pipeline reports a degraded state and routes to manual review.",
];

export default function AboutPage() {
  return (
    <div className="space-y-6">
      <section className="panel rounded-3xl p-6 sm:p-8">
        <div className="flex items-center gap-3">
          <div className="grid size-11 place-items-center rounded-2xl bg-teal-300/10">
            <BookOpenText className="size-5 text-teal-200" />
          </div>
          <div>
            <p className="text-[11px] uppercase tracking-[0.2em] text-teal-200/70">
              Architecture notes
            </p>
            <h2 className="mt-1 text-2xl font-semibold text-white">
              Built for traceability before automation
            </h2>
          </div>
        </div>
        <p className="mt-5 max-w-3xl text-sm leading-relaxed text-slate-400">
          This interface is a university research deliverable. Its purpose is to make a
          multi-agent credit-risk pipeline inspectable: every agent output is visible,
          every fallback is explicit, and the business rule remains separate from the model.
        </p>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        {SECTIONS.map((section) => {
          const Icon = section.icon;
          return (
            <div key={section.title} className="panel-soft rounded-2xl p-6">
              <div className="flex items-center gap-3">
                <Icon className="size-4 text-teal-200" />
                <h3 className="text-base font-medium text-white">{section.title}</h3>
              </div>
              <p className="mt-4 text-sm leading-relaxed text-slate-400">{section.body}</p>
            </div>
          );
        })}
      </section>

      <section className="panel rounded-3xl p-6">
        <h3 className="text-lg font-medium text-white">Known limitations</h3>
        <ul className="mt-4 grid gap-3 sm:grid-cols-2">
          {LIMITATIONS.map((item) => (
            <li key={item} className="flex gap-2 text-sm leading-relaxed text-slate-400">
              <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-slate-600" />
              {item}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
