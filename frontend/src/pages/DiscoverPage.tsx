import { useEffect, useMemo, useState } from "react";
import { ArrowUpRight, BookOpen, Database, Network } from "lucide-react";
import { api } from "../api";
import { MetricTile, PageIntro, Panel, StateNote, Tabs } from "../components/ui";
import type {
  CatalogResponse,
  DocumentDetail,
  DocumentSummary,
  HealthResponse,
  ProfileFeature,
  RuntimeConfig,
  TransactionFeature,
  ScenarioSummary,
  WorkspaceKey,
} from "../types";
import { formatNumber, formatPercent } from "../utils";

type DiscoverTab = "overview" | "architecture" | "agents" | "data" | "docs";

interface DiscoverPageProps {
  health: HealthResponse | null;
  config: RuntimeConfig | null;
  catalog: CatalogResponse | null;
  scenarios: ScenarioSummary[];
  onNavigate: (workspace: WorkspaceKey) => void;
}

interface Stage {
  id: string;
  index: string;
  title: string;
  input: string;
  output: string;
  detail: string;
  source: string;
}

const STAGES: Stage[] = [
  {
    id: "intake",
    index: "00",
    title: "Intake & validation",
    input: "Applicant record + optional monthly history",
    output: "Validated, label-free payload",
    detail:
      "The intake boundary rejects TARGET before any agent runs. It preserves the real applicant identifier and accepts an optional transaction history.",
    source: "backend/schemas.py · agents/coordinator/coordinator.py",
  },
  {
    id: "profile",
    index: "01",
    title: "Profile Agent",
    input: "121 prepared applicant fields",
    output: "Default probability + threshold class",
    detail:
      "The saved Random Forest preprocessor applies training medians, categorical MISSING tokens, one-hot encoding and the DAYS_EMPLOYED sentinel rule. Model and threshold are unchanged.",
    source: "models/profile_agent/profile_preprocessing_summary.json",
  },
  {
    id: "transaction",
    index: "02",
    title: "Transaction Agent",
    input: "Up to 96 chronological monthly records",
    output: "Probability, or explicit no_history status",
    detail:
      "The saved pipeline applies median imputation, signed log1p on 12 features and RobustScaler. Missing histories take a documented branch rather than a fabricated score.",
    source: "models/transaction_agent/transaction_preprocessing_config.json",
  },
  {
    id: "decision",
    index: "03",
    title: "Decision Agent",
    input: "Profile probability, transaction probability, history flag",
    output: "Final model probability + threshold class",
    detail:
      "A saved Logistic Regression fuses exactly three ordered inputs with constant-zero imputation and StandardScaler. It is a model output, not a lending decision.",
    source: "models/decision_agent/decision_agent_config.json",
  },
  {
    id: "policy",
    index: "04",
    title: "Business policy",
    input: "Frozen final probability",
    output: "approve / reject / manual_review",
    detail:
      "A configurable educational layer sits above the model. Its margins do not alter the probability, classification, threshold, or explanation input.",
    source: "agents/coordinator/coordinator.py · docs/business_policy.md",
  },
  {
    id: "explanation",
    index: "05",
    title: "Explanation layer",
    input: "Frozen evaluation snapshot",
    output: "Grounded text or deterministic fallback",
    detail:
      "The shared explanation service validates structured responses and copies the recommendation from the frozen policy output. No provider is assumed to be running.",
    source: "src/common/explanation.py · src/common/ollama.py",
  },
];

const AGENTS = [
  {
    name: "Profile Agent",
    family: "Random Forest · rf_unweighted",
    role: "Reads the applicant profile and emits the first probability.",
    boundary: "Does not see transaction history or the training label.",
  },
  {
    name: "Transaction Agent",
    family: "GRU · monthly sequence",
    role: "Reads up to 96 contractual-month records and emits the second probability.",
    boundary: "Returns no_history when no card history exists; never substitutes a zero-risk score.",
  },
  {
    name: "Decision Agent",
    family: "Logistic Regression · C=0.1",
    role: "Fuses the two model probabilities and the history flag.",
    boundary: "Uses a frozen validation-selected threshold; it is not a policy engine.",
  },
  {
    name: "Explanation Service",
    family: "Optional Ollama adapter · validated JSON",
    role: "Explains an already completed evaluation in plain language.",
    boundary: "Cannot change numbers, thresholds, classes, or recommendations; falls back deterministically.",
  },
];

function metricTriple(block: CatalogResponse["metrics"]["profile"] | undefined) {
  if (!block) return { pr: null, roc: null, f1: null, n: 0 };
  return {
    pr: typeof block.test.pr_auc === "number" ? block.test.pr_auc : null,
    roc: typeof block.test.roc_auc === "number" ? block.test.roc_auc : null,
    f1: typeof block.test.f1_score === "number" ? block.test.f1_score : null,
    n: block.test_applicants,
  };
}

export default function DiscoverPage({
  health,
  config,
  catalog,
  scenarios,
  onNavigate,
}: DiscoverPageProps) {
  const [tab, setTab] = useState<DiscoverTab>("overview");
  const [activeStage, setActiveStage] = useState(STAGES[0].id);
  const [schemaSource, setSchemaSource] = useState<"profile" | "transaction">("profile");
  const [query, setQuery] = useState("");
  const [group, setGroup] = useState("All groups");
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [documentId, setDocumentId] = useState<string>("");
  const [documentDetail, setDocumentDetail] = useState<DocumentDetail | null>(null);
  const [docsError, setDocsError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api
      .docs()
      .then((result) => {
        if (!active) return;
        setDocuments(result.documents.filter((item) => item.available));
        setDocumentId((current) => current || result.documents.find((item) => item.available)?.id || "");
      })
      .catch((error: unknown) => {
        if (active) setDocsError(error instanceof Error ? error.message : "Documentation could not be loaded.");
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!documentId) return;
    let active = true;
    setDocumentDetail(null);
    api
      .document(documentId)
      .then((result) => active && setDocumentDetail(result))
      .catch((error: unknown) => {
        if (active) setDocsError(error instanceof Error ? error.message : "Document could not be loaded.");
      });
    return () => {
      active = false;
    };
  }, [documentId]);

  const stage = STAGES.find((item) => item.id === activeStage) ?? STAGES[0];
  const profileMetrics = metricTriple(catalog?.metrics.profile);
  const txMetrics = metricTriple(catalog?.metrics.transaction);
  const decisionMetrics = metricTriple(catalog?.metrics.decision);

  const groups = useMemo(() => {
    if (schemaSource === "profile") {
      const names = catalog?.profile.features.map((feature) => feature.group) ?? [];
      return ["All groups", ...Array.from(new Set(names))];
    }
    return ["All groups", "Numerical", "Binary"];
  }, [catalog, schemaSource]);

  const visibleFeatures = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (schemaSource === "profile") {
      return (catalog?.profile.features ?? []).filter(
        (feature) =>
          (group === "All groups" || feature.group === group) &&
          (!needle || feature.name.toLowerCase().includes(needle) || feature.description.toLowerCase().includes(needle)),
      );
    }
    return (catalog?.transaction.features ?? []).filter(
      (feature) =>
        (group === "All groups" || (group === "Binary" ? feature.type === "binary" : feature.type === "numeric")) &&
        (!needle || feature.name.toLowerCase().includes(needle) || feature.description.toLowerCase().includes(needle)),
    );
  }, [catalog, group, query, schemaSource]);

  return (
    <div>
      <PageIntro
        index="01"
        title="A research platform for one preserved pipeline"
        description="Discover the system as it exists: three trained agents, one deterministic coordinator, a separate educational policy layer, and an optional explanation service. Every number shown here comes from a saved artifact or a live probe."
        aside={
          <div className="flex flex-wrap gap-2">
            <button type="button" className="btn" onClick={() => onNavigate("assess")}>
              Open assessment
            </button>
            <button type="button" className="btn btn-primary" onClick={() => setTab("architecture")}>
              Inspect architecture
            </button>
          </div>
        }
      />

      <Tabs
        items={[
          { key: "overview", label: "Overview" },
          { key: "architecture", label: "System architecture" },
          { key: "agents", label: "Agent directory" },
          { key: "data", label: "Dataset explorer" },
          { key: "docs", label: "Project documentation" },
        ]}
        value={tab}
        onChange={setTab}
      />

      <div className="pt-7">
        {tab === "overview" && (
          <div className="space-y-6">
            <div className="grid gap-4 md:grid-cols-3">
              <MetricTile label="Profile RF · test PR-AUC" value={formatNumber(profileMetrics.pr, 4)} detail={`${profileMetrics.n.toLocaleString()} applicants · saved test artifact`} />
              <MetricTile label="Transaction GRU · test PR-AUC" value={formatNumber(txMetrics.pr, 4)} detail={`${profileMetrics.n && txMetrics.n ? txMetrics.n.toLocaleString() : "—"} applicants with history · different population`} />
              <MetricTile label="Decision LR · test ROC-AUC" value={formatNumber(decisionMetrics.roc, 4)} detail={`${decisionMetrics.n.toLocaleString()} applicants · modest gain over profile`} tone="positive" />
            </div>

            <div className="grid gap-6 xl:grid-cols-[minmax(0,1.35fr)_minmax(320px,0.65fr)]">
              <Panel eyebrow="System thesis" title="The workflow is deterministic and inspectable">
                <p className="muted text-sm leading-relaxed">
                  Coordinator order is fixed. The only branch is the documented no-history path. Thresholds were
                  selected on validation data and frozen before test evaluation. The frontend renders outputs; it
                  does not recompute model scores or alter business policy.
                </p>
                <div className="mt-6 grid gap-3 sm:grid-cols-3">
                  {STAGES.slice(1, 4).map((item, index) => (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => {
                        setActiveStage(item.id);
                        setTab("architecture");
                      }}
                      className="border border-[var(--line)] p-4 text-left transition hover:border-[var(--accent)]"
                    >
                      <p className="mono text-[10px] text-[var(--accent)]">0{index + 1}</p>
                      <p className="mt-2 text-sm">{item.title}</p>
                      <p className="muted mt-2 text-[11px] leading-relaxed">{item.output}</p>
                    </button>
                  ))}
                </div>
              </Panel>

              <Panel eyebrow="Live context" title="What the UI can assert">
                <div className="space-y-4 text-sm">
                  <div className="flex items-center justify-between gap-4 border-b border-[var(--line)] pb-3">
                    <span className="muted">API status</span>
                    <span className="tag">{health?.status ?? "unavailable"}</span>
                  </div>
                  <div className="flex items-center justify-between gap-4 border-b border-[var(--line)] pb-3">
                    <span className="muted">Demo scenarios</span>
                    <span className="mono">{scenarios.length || "—"}</span>
                  </div>
                  <div className="flex items-center justify-between gap-4 border-b border-[var(--line)] pb-3">
                    <span className="muted">Profile inputs</span>
                    <span className="mono">{catalog?.profile.input_count ?? "—"}</span>
                  </div>
                  <div className="flex items-center justify-between gap-4 border-b border-[var(--line)] pb-3">
                    <span className="muted">Transaction features</span>
                    <span className="mono">{catalog?.transaction.feature_count ?? "—"}</span>
                  </div>
                  <div className="flex items-center justify-between gap-4">
                    <span className="muted">Explanation provider</span>
                    <span className="mono text-xs">{config?.explanation.configured ? config.explanation.model : "fallback"}</span>
                  </div>
                </div>
                <button type="button" className="btn mt-6 w-full" onClick={() => onNavigate("system")}>
                  Open system diagnostics
                </button>
              </Panel>
            </div>

            <Panel eyebrow="Evidence boundary" title="Read the metrics with their limitations">
              <div className="grid gap-4 md:grid-cols-2">
                {Object.entries(catalog?.metrics.notes ?? {}).map(([key, value]) => (
                  <div key={key} className="border-l border-[var(--accent)] pl-4">
                    <p className="eyebrow">{key.replaceAll("_", " ")}</p>
                    <p className="muted mt-2 text-xs leading-relaxed">{value}</p>
                  </div>
                ))}
                {!catalog && <StateNote kind="info">Catalog evidence is still loading.</StateNote>}
              </div>
            </Panel>
          </div>
        )}

        {tab === "architecture" && (
          <div className="grid gap-6 xl:grid-cols-[minmax(0,1.25fr)_minmax(340px,0.75fr)]">
            <Panel eyebrow="Interactive map" title="Select a stage to inspect its contract">
              <p className="muted mb-5 text-xs leading-relaxed">
                The coordinator is a linear Python workflow, not a graph framework. The branch at the Transaction
                Agent is the only alternate route.
              </p>
              <div className="space-y-2">
                {STAGES.map((item, index) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setActiveStage(item.id)}
                    className={`grid w-full gap-3 border p-4 text-left transition sm:grid-cols-[48px_minmax(0,1fr)_minmax(0,1fr)] ${
                      activeStage === item.id ? "border-[var(--accent)] bg-[var(--accent-soft)]" : "border-[var(--line)] hover:border-[var(--line-strong)]"
                    }`}
                  >
                    <span className="mono text-xs text-[var(--accent)]">{item.index}</span>
                    <span>
                      <span className="block text-sm">{item.title}</span>
                      <span className="muted mt-1 block text-[10px]">in: {item.input}</span>
                    </span>
                    <span className="muted text-[10px] sm:text-right">out: {item.output}</span>
                    {index < STAGES.length - 1 && <span className="sr-only">then</span>}
                  </button>
                ))}
              </div>
            </Panel>
            <Panel eyebrow={`Stage ${stage.index}`} title={stage.title}>
              <p className="text-sm leading-relaxed">{stage.detail}</p>
              <div className="mt-6 space-y-4">
                <div>
                  <p className="label">Input contract</p>
                  <p className="mono text-xs">{stage.input}</p>
                </div>
                <div>
                  <p className="label">Output contract</p>
                  <p className="mono text-xs">{stage.output}</p>
                </div>
                <div>
                  <p className="label">Authoritative source</p>
                  <p className="mono text-[11px] text-[var(--muted)]">{stage.source}</p>
                </div>
              </div>
              {catalog && (
                <div className="mt-6 border-t border-[var(--line)] pt-4">
                  <p className="eyebrow">Frozen thresholds</p>
                  <div className="mono mt-3 space-y-2 text-[11px]">
                    <div className="flex justify-between gap-3"><span>Profile RF</span><span>{formatNumber(catalog.profile.threshold, 6)}</span></div>
                    <div className="flex justify-between gap-3"><span>Decision LR</span><span>{formatNumber(catalog.decision.threshold, 6)}</span></div>
                  </div>
                </div>
              )}
            </Panel>
          </div>
        )}

        {tab === "agents" && (
          <div className="grid gap-4 md:grid-cols-2">
            {AGENTS.map((agent) => (
              <Panel key={agent.name} eyebrow={agent.family} title={agent.name}>
                <p className="text-sm leading-relaxed">{agent.role}</p>
                <div className="mt-5 border-l-2 border-[var(--warning)] pl-4">
                  <p className="label">Boundary</p>
                  <p className="muted mt-1 text-xs leading-relaxed">{agent.boundary}</p>
                </div>
              </Panel>
            ))}
          </div>
        )}

        {tab === "data" && (
          <Panel
            eyebrow="Schema-level exploration"
            title="Inspect exact model input names without loading datasets"
            action={
              <div className="flex flex-wrap gap-2">
                <button type="button" className={`btn ${schemaSource === "profile" ? "btn-primary" : ""}`} onClick={() => { setSchemaSource("profile"); setGroup("All groups"); }}>
                  Profile · {catalog?.profile.input_count ?? "—"}
                </button>
                <button type="button" className={`btn ${schemaSource === "transaction" ? "btn-primary" : ""}`} onClick={() => { setSchemaSource("transaction"); setGroup("All groups"); }}>
                  Transaction · {catalog?.transaction.feature_count ?? "—"}
                </button>
              </div>
            }
          >
            <div className="mb-5 grid gap-4 sm:grid-cols-[minmax(0,1fr)_220px]">
              <label className="block">
                <span className="label">Search exact field name or description</span>
                <input className="input input-mono" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="AMT_CREDIT / STATUS_Active" />
              </label>
              <label className="block">
                <span className="label">Category</span>
                <select className="input" value={group} onChange={(event) => setGroup(event.target.value)}>
                  {groups.map((item) => <option key={item}>{item}</option>)}
                </select>
              </label>
            </div>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <p className="muted text-xs">
                {visibleFeatures.length} of {schemaSource === "profile" ? catalog?.profile.features.length ?? 0 : catalog?.transaction.features.length ?? 0} fields · source: {schemaSource === "profile" ? catalog?.profile.source : catalog?.transaction.source}
              </p>
              <span className="tag tag-negative">TARGET never exposed</span>
            </div>
            <div className="scroll-region border border-[var(--line)]">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Exact name</th>
                    <th>Type</th>
                    <th>Description</th>
                    <th>Schema facts</th>
                    <th>Missing</th>
                  </tr>
                </thead>
                <tbody>
                  {visibleFeatures.map((feature) => {
                    const profileFeature = schemaSource === "profile" ? (feature as ProfileFeature) : null;
                    const transactionFeature = schemaSource === "transaction" ? (feature as TransactionFeature) : null;
                    return (
                      <tr key={feature.name}>
                        <td className="mono">{feature.name}</td>
                        <td className="mono">{feature.type}</td>
                        <td className="muted max-w-md">{feature.description}</td>
                        <td className="mono text-[10px]">
                          {profileFeature
                            ? [
                                profileFeature.derived ? "derived" : null,
                                profileFeature.median !== null && profileFeature.median !== undefined ? `median ${profileFeature.median}` : null,
                                transactionFeature?.log_transform ? "signed log" : null,
                              ].filter(Boolean).join(" · ") || "—"
                            : [
                                transactionFeature?.log_transform ? "signed log1p" : null,
                                transactionFeature?.training_imputation ? `impute ${transactionFeature.training_median ?? "saved median"}` : null,
                                transactionFeature?.robust_center !== null && transactionFeature?.robust_center !== undefined ? `center ${formatNumber(transactionFeature.robust_center, 2)}` : null,
                              ].filter(Boolean).join(" · ") || "—"}
                        </td>
                        <td className="mono">{profileFeature?.missing_rate !== null && profileFeature?.missing_rate !== undefined ? formatPercent(profileFeature.missing_rate, 1) : "—"}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              {visibleFeatures.length === 0 && <p className="p-6 text-center text-xs text-[var(--muted)]">No fields match this filter.</p>}
            </div>
            <div className="mt-4">
              <button type="button" className="btn" onClick={() => setTab("docs")}>
                Open project documentation
              </button>
            </div>
          </Panel>
        )}

        {tab === "docs" && (
          <div className="grid gap-6 lg:grid-cols-[280px_minmax(0,1fr)]">
            <Panel eyebrow="Allowlisted files" title="Project documentation">
              {docsError && <StateNote kind="error">{docsError}</StateNote>}
              <div className="space-y-1">
                {documents.map((doc) => (
                  <button
                    key={doc.id}
                    type="button"
                    onClick={() => setDocumentId(doc.id)}
                    className={`flex w-full items-center gap-2 border-l-2 px-3 py-2 text-left text-sm transition ${
                      documentId === doc.id ? "border-[var(--accent)] bg-[var(--accent-soft)]" : "border-transparent hover:bg-[var(--surface-2)]"
                    }`}
                  >
                    <BookOpen className="size-3.5 text-[var(--muted)]" />
                    {doc.title}
                  </button>
                ))}
                {documents.length === 0 && !docsError && <p className="muted text-xs">Loading documents…</p>}
              </div>
            </Panel>
            <Panel eyebrow={documentDetail?.id ?? "document"} title={documentDetail?.title ?? "Select a document"}>
              {documentDetail ? (
                <pre className="scroll-region max-h-[70vh] overflow-auto whitespace-pre-wrap font-mono text-[11px] leading-relaxed text-[var(--muted)]">
                  {documentDetail.content}
                </pre>
              ) : (
                <div className="flex min-h-[360px] flex-col items-center justify-center text-center">
                  <Network className="size-8 text-[var(--faint)]" />
                  <p className="muted mt-4 text-sm">Choose a document to read its source text.</p>
                </div>
              )}
              <div className="mt-5 flex items-center gap-2 border-t border-[var(--line)] pt-4 text-[11px] text-[var(--faint)]">
                <Database className="size-3.5" /> Only repository files in the allowlist are served.
                <ArrowUpRight className="ml-auto size-3.5" />
              </div>
            </Panel>
          </div>
        )}
      </div>
    </div>
  );
}
