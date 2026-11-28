import { useEffect, useReducer, useRef, useState } from "react";
import { ArrowRight, Send, ShieldCheck } from "lucide-react";
import { api } from "../api";
import { EmptyState, Field, KeyValue, PageIntro, Panel, StateNote, Toggle } from "../components/ui";
import { explanationReducer, initialExplanationState } from "../explanationState";
import { compactAssessmentLabel } from "../labels";
import type { AssessmentRecord, RuntimeConfig, WorkspaceKey } from "../types";
import { formatNumber, formatPercent, recommendationLabel } from "../utils";

interface AssistantPageProps {
  assessments: AssessmentRecord[];
  config: RuntimeConfig | null;
  onNavigate: (workspace: WorkspaceKey) => void;
}

const QUESTIONS = [
  "Explain this evaluation in plain language.",
  "Which stage produced the final probability?",
  "What are the limits of this assessment?",
  "How is the policy recommendation different from the model class?",
];

export default function AssistantPage({ assessments, config, onNavigate }: AssistantPageProps) {
  const [selectedId, setSelectedId] = useState("");
  const [question, setQuestion] = useState(QUESTIONS[0]);
  const [enabled, setEnabled] = useState(true);
  const [requestState, dispatch] = useReducer(explanationReducer, initialExplanationState());
  const generationRef = useRef(0);
  const { explanation, running, error } = requestState;

  useEffect(() => {
    if (!selectedId && assessments.length > 0) setSelectedId(assessments[0].id);
  }, [assessments, selectedId]);

  useEffect(() => {
    if (requestState.selectedId === selectedId) return;
    generationRef.current += 1;
    dispatch({ type: "select", id: selectedId });
  }, [selectedId, requestState.selectedId]);

  const selected = assessments.find((item) => item.id === selectedId) ?? null;
  const snapshot = selected?.result ?? null;
  const sourceIsModel = explanation?.source === "language_model";
  const frozenRecommendation = snapshot?.business_recommendation.recommendation;
  const recommendationMatches = Boolean(
    explanation?.recommendation && frozenRecommendation && explanation.recommendation === frozenRecommendation,
  );

  async function ask() {
    if (!snapshot) return;
    const requestedSnapshot = snapshot;
    const requestedQuestion = question;
    const requestedEnabled = enabled;
    const generation = generationRef.current + 1;
    generationRef.current = generation;
    dispatch({ type: "start", generation });
    try {
      const next = await api.explainSnapshot(
        requestedSnapshot,
        requestedQuestion || null,
        requestedEnabled,
      );
      dispatch({ type: "result", generation, result: next });
    } catch (err) {
      dispatch({
        type: "failure",
        generation,
        error: err instanceof Error ? err.message : "Explanation request failed.",
      });
    }
  }

  return (
    <div>
      <PageIntro
        index="05"
        title="Explanations grounded in completed assessments"
        description="This workspace never predicts. It reads a frozen evaluation snapshot, sends only safe output fields to the shared explanation service, and displays a validated response or a deterministic fallback. The recommendation is always copied from the policy output."
        aside={
          <div className="tag">
            {config?.explanation.configured ? `provider: ${config.explanation.provider} / ${config.explanation.model}` : "provider: unconfigured · fallback"}
          </div>
        }
      />

      {!snapshot ? (
        <EmptyState title="No frozen assessment snapshot is available">
          Run an assessment first. Explanations require a real evaluation result and cannot be generated from a
          typed-in score.
        </EmptyState>
      ) : (
        <div className="grid gap-6 xl:grid-cols-[340px_minmax(0,1fr)]">
          <div className="space-y-5">
            <Panel eyebrow="Grounded input" title="Select a completed assessment">
              <Field label="Snapshot">
                <select className="input" value={selectedId} onChange={(event) => setSelectedId(event.target.value)}>
                  {assessments.map((item) => (
                    <option key={item.id} value={item.id} title={item.label}>{compactAssessmentLabel(item.label)} · {new Date(item.createdAt).toLocaleTimeString()}</option>
                  ))}
                </select>
              </Field>
              <div className="mt-5 space-y-3">
                <KeyValue label="Final probability" value={formatPercent(snapshot.final_decision.default_probability, 4)} />
                <KeyValue label="Frozen threshold" value={formatNumber(snapshot.final_decision.threshold, 6)} />
                <KeyValue label="Model class" value={String(snapshot.final_decision.risk_label ?? "—")} mono={false} />
                <KeyValue label="Policy recommendation" value={recommendationLabel(snapshot.business_recommendation.recommendation)} mono={false} />
              </div>
              <button type="button" className="btn mt-5 w-full" onClick={() => onNavigate("assess")}>
                Run another assessment <ArrowRight className="size-3.5" />
              </button>
            </Panel>

            <Panel eyebrow="Central service" title="One explanation architecture">
              <div className="space-y-3 text-[0.82rem] leading-relaxed">
                <p className="muted">
                  A single shared explanation service and prompt template are used across the platform. Its provider
                  is currently{" "}
                  <strong className="text-[var(--ink)]">
                    {config?.explanation.configured ? config.explanation.provider ?? "configured" : "not configured"}
                  </strong>
                  .
                </p>
                <p className="muted">
                  It receives only frozen stage statuses, probabilities, thresholds, class and policy output. Responses
                  are validated as JSON; the recommendation is copied from the frozen policy result.
                </p>
                <p className="muted">
                  It cannot change a probability, classification, threshold or recommendation; make a lending
                  decision; or access the training label, raw datasets or private artifacts.
                </p>
                {!config?.explanation.configured && (
                  <StateNote kind="info">Deterministic fallback is active. No live language model is running.</StateNote>
                )}
              </div>
            </Panel>

            <Panel eyebrow="Question" title="Ask within the snapshot">
              <div className="flex flex-wrap gap-2">
                {QUESTIONS.map((item) => (
                  <button key={item} type="button" className="btn text-left text-[11px]" onClick={() => setQuestion(item)}>
                    {item}
                  </button>
                ))}
              </div>
              <div className="mt-5">
                <Field label="Your question">
                  <textarea className="input h-28 resize-y" value={question} onChange={(event) => setQuestion(event.target.value)} maxLength={2000} />
                </Field>
                <p className="muted mt-2 text-[11px] leading-relaxed">
                  Questions are answered only from the frozen snapshot fields listed here. The training label,
                  raw datasets, feature values and independent lending judgments are outside that context.
                </p>
              </div>
              <div className="mt-4">
                <Toggle
                  checked={enabled}
                  onChange={setEnabled}
                  label="Allow configured explanation provider"
                  description="Disabling this forces the deterministic fallback; probabilities and policy stay untouched either way."
                />
              </div>
              <button type="button" className="btn btn-primary mt-5 w-full" onClick={() => void ask()} disabled={running}>
                <Send className="size-3.5" /> {running ? "Explaining…" : "Generate grounded explanation"}
              </button>
            </Panel>
          </div>

          <div className="space-y-6">
            {error && <StateNote kind="error">{error}</StateNote>}

            {!explanation ? (
              <Panel eyebrow="Ready" title="No explanation generated for this snapshot yet">
                <p className="muted text-sm leading-relaxed">
                  The assistant can explain preprocessing, stage outputs, saved metrics, architecture limitations,
                  and policy boundaries. It cannot change a number or make a lending decision.
                </p>
                <div className="mt-6 grid gap-3 sm:grid-cols-2">
                  <div className="border-l-2 border-[var(--accent)] pl-4">
                    <p className="eyebrow">Allowed context</p>
                    <p className="muted mt-2 text-xs leading-relaxed">Frozen stage status, probability, threshold, class, and policy recommendation.</p>
                  </div>
                  <div className="border-l-2 border-[var(--warning)] pl-4">
                    <p className="eyebrow">Blocked context</p>
                    <p className="muted mt-2 text-xs leading-relaxed">Training label, raw datasets, feature values, and independent lending judgments.</p>
                  </div>
                </div>
              </Panel>
            ) : (
              <>
                <Panel
                  eyebrow={`status · ${explanation.status}`}
                  title={sourceIsModel ? "Genuine language-model explanation" : "Deterministic fallback explanation"}
                  action={<span className={`tag ${sourceIsModel ? "tag-accent" : "tag-warning"}`}>{explanation.source ?? "unknown"}</span>}
                >
                  {!sourceIsModel && (
                    <div className="mb-5">
                      <StateNote kind="info">
                        {explanation.message ?? "No language model was used. This text was assembled deterministically from the frozen snapshot."}
                      </StateNote>
                    </div>
                  )}
                  <p className="text-sm leading-relaxed">{explanation.summary ?? "No summary was returned."}</p>
                  <div className="mt-6 grid gap-6 md:grid-cols-2">
                    <div>
                      <p className="eyebrow">Observations</p>
                      <ul className="mt-3 space-y-2">
                        {(explanation.observations ?? []).map((item, index) => (
                          <li key={index} className="muted border-b border-[var(--line)] pb-2 text-xs leading-relaxed">{item}</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <p className="eyebrow">Caveats</p>
                      <ul className="mt-3 space-y-2">
                        {(explanation.caveats ?? []).map((item, index) => (
                          <li key={index} className="muted border-b border-[var(--line)] pb-2 text-xs leading-relaxed">{item}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                  <div className="mt-6 flex flex-wrap items-center gap-3 border-t border-[var(--line)] pt-4">
                    <ShieldCheck className="size-4 text-[var(--positive)]" />
                    <span className="text-xs">
                      Returned recommendation: <strong>{recommendationLabel(explanation.recommendation)}</strong>
                    </span>
                    {explanation.recommendation && frozenRecommendation ? (
                      <span className={`tag ${recommendationMatches ? "tag-positive" : "tag-negative"}`}>
                        {recommendationMatches ? "matches frozen policy" : "mismatch"}
                      </span>
                    ) : (
                      <span className="tag">recommendation unavailable</span>
                    )}
                  </div>
                  {sourceIsModel && (
                    <p className="faint mt-4 text-[11px]">
                      provider: {explanation.provider ?? "—"} · model: {explanation.model ?? "—"}
                    </p>
                  )}
                </Panel>

                <Panel eyebrow="Frozen snapshot" title="Stored evaluation result (local only)">
                  <p className="muted mb-4 text-[11px] leading-relaxed">
                    Only the permitted stage outputs are sent for explanation. Applicant feature values and
                    validation payloads remain in this browser and are shown here for audit only.
                  </p>
                  <pre className="mono scroll-region max-h-[420px] overflow-auto bg-[var(--surface-2)] p-4 text-[10px] leading-relaxed text-[var(--muted)]">
                    {JSON.stringify(snapshot, null, 2)}
                  </pre>
                </Panel>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
