import { useEffect, useMemo, useRef, useState } from "react";
import { Activity, ArrowRight, Braces, Copy, Play, Plus, RefreshCw, Trash2 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, assertNoTarget } from "../api";
import { shouldApplyPreview } from "../previewState";
import {
  EmptyState,
  Field,
  KeyValue,
  PageIntro,
  Panel,
  ProbabilityBar,
  StateNote,
  Tabs,
  Toggle,
} from "../components/ui";
import type {
  AssessmentRecord,
  CatalogResponse,
  EvaluationPayload,
  EvaluationResult,
  JsonRecord,
  PreviewProfileResponse,
  PreviewTransactionResponse,
  ProfileFeature,
  ScenarioSummary,
  WorkspaceKey,
} from "../types";
import {
  formatNumber,
  formatPercent,
  recommendationLabel,
  recommendationTone,
  resolveGenerationSeed,
  toneClasses,
} from "../utils";

type AssessTab = "applicant" | "transactions" | "result";
type InputMode = "studio" | "custom";

interface AssessPageProps {
  scenarios: ScenarioSummary[];
  catalog: CatalogResponse | null;
  onAssessment: (record: AssessmentRecord) => void;
  onNavigate: (workspace: WorkspaceKey) => void;
}

function isRecord(value: unknown): value is JsonRecord {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

function asNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function numericInput(value: unknown): string {
  const number = asNumber(value);
  return number === null ? "" : String(number);
}

function makeId(): string {
  return typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : `assessment-${Date.now()}`;
}

function featureWarnings(feature: ProfileFeature, value: unknown): string[] {
  const warnings: string[] = [];
  if (feature.warning) warnings.push(feature.warning);
  const number = asNumber(value);
  if (feature.type === "numeric" && number === null) warnings.push("Not set; fitted pipeline will impute.");
  if (
    number !== null &&
    typeof feature.p05 === "number" &&
    typeof feature.p95 === "number" &&
    (number < feature.p05 || number > feature.p95)
  ) {
    warnings.push("Outside the training 5–95% range.");
  }
  if (typeof feature.missing_rate === "number" && feature.missing_rate > 0.35) {
    warnings.push(`Training missingness ${formatPercent(feature.missing_rate, 1)}.`);
  }
  return warnings;
}

export default function AssessPage({ scenarios, catalog, onAssessment, onNavigate }: AssessPageProps) {
  const [tab, setTab] = useState<AssessTab>("applicant");
  const [inputMode, setInputMode] = useState<InputMode>("studio");
  const [application, setApplication] = useState<JsonRecord>({});
  const [history, setHistory] = useState<JsonRecord[] | null>(null);
  const [scenarioId, setScenarioId] = useState("");
  const [seed, setSeed] = useState(42);
  const [seedLocked, setSeedLocked] = useState(false);
  const [riskBias, setRiskBias] = useState(0);
  const [months, setMonths] = useState(12);
  const [advanced, setAdvanced] = useState(false);
  const [group, setGroup] = useState("All groups");
  const [query, setQuery] = useState("");
  const [customText, setCustomText] = useState(
    JSON.stringify(
      { applicant_id: null, applicant_data: {}, transaction_history: null, explanation_enabled: true },
      null,
      2,
    ),
  );
  const [profilePreview, setProfilePreview] = useState<PreviewProfileResponse | null>(null);
  const [transactionPreview, setTransactionPreview] = useState<PreviewTransactionResponse | null>(null);
  const profilePreviewGeneration = useRef(0);
  const transactionPreviewGeneration = useRef(0);
  const [selectedMonth, setSelectedMonth] = useState(0);
  const [chartMetric, setChartMetric] = useState("AMT_BALANCE");
  const [result, setResult] = useState<EvaluationResult | null>(null);
  const [running, setRunning] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [syntheticMetadata, setSyntheticMetadata] = useState<JsonRecord | null>(null);

  useEffect(() => {
    if (!catalog || Object.keys(application).length > 0) return;
    const initial: JsonRecord = {};
    catalog.profile.features.forEach((feature) => {
      initial[feature.name] =
        feature.type === "numeric"
          ? feature.median ?? 0
          : (feature.categories?.[0] as string | undefined) ?? "MISSING";
    });
    initial.SK_ID_CURR = 9_000_000;
    setApplication(initial);
  }, [catalog, application]);

  useEffect(() => {
    if (!scenarioId && scenarios.length > 0) setScenarioId(scenarios[0].id);
  }, [scenarios, scenarioId]);

  // A preview belongs to the exact inputs that produced it. Any edit clears it
  // and invalidates an in-flight response so stale text cannot be shown.
  useEffect(() => {
    profilePreviewGeneration.current += 1;
    setProfilePreview(null);
  }, [application]);

  useEffect(() => {
    transactionPreviewGeneration.current += 1;
    setTransactionPreview(null);
  }, [history]);

  const groups = useMemo(() => {
    const names = catalog?.profile.features.map((feature) => feature.group) ?? [];
    return ["All groups", ...Array.from(new Set(names))];
  }, [catalog]);

  const visibleFeatures = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return (catalog?.profile.features ?? []).filter(
      (feature) =>
        (advanced || group === "All groups" || feature.group === group) &&
        (!needle || feature.name.toLowerCase().includes(needle) || feature.description.toLowerCase().includes(needle)),
    );
  }, [advanced, catalog, group, query]);

  const filledCount = useMemo(
    () => (catalog?.profile.features ?? []).filter((feature) => application[feature.name] !== undefined).length,
    [application, catalog],
  );

  const transactionRows = useMemo(
    () =>
      (history ?? []).map((record, index) => ({
        index,
        month: asNumber(record.MONTHS_BALANCE) ?? index - (history?.length ?? 0),
        balance: asNumber(record.AMT_BALANCE),
        limit: asNumber(record.AMT_CREDIT_LIMIT_ACTUAL),
        payment: asNumber(record.AMT_PAYMENT_TOTAL_CURRENT),
        drawings: asNumber(record.AMT_DRAWINGS_CURRENT),
        dpd: asNumber(record.SK_DPD),
      })),
    [history],
  );

  // Readouts are drawn from the current editor values and saved schema metadata.
  // The p05–p95 marker is a training reference, not a model contribution or score.
  const applicantSummary = useMemo(() => {
    const features = catalog?.profile.features ?? [];
    const names = [
      "SK_ID_CURR",
      "AMT_INCOME_TOTAL",
      "AMT_CREDIT",
      "AMT_ANNUITY",
      "AMT_GOODS_PRICE",
      "CNT_CHILDREN",
      "DAYS_EMPLOYED",
      "EXT_SOURCE_1",
      "EXT_SOURCE_2",
      "EXT_SOURCE_3",
      "CODE_GENDER",
      "NAME_CONTRACT_TYPE",
    ];
    const fields = names.map((name) => {
      const feature = features.find((item) => item.name === name);
      const raw = application[name];
      const numeric = asNumber(raw);
      const hasBand =
        feature !== undefined &&
        typeof feature.p05 === "number" &&
        typeof feature.p95 === "number" &&
        feature.p95 > feature.p05;
      const position =
        numeric !== null && hasBand && feature
          ? Math.min(1, Math.max(0, (numeric - (feature.p05 as number)) / ((feature.p95 as number) - (feature.p05 as number))))
          : null;
      return {
        name,
        value:
          raw === undefined || raw === null || raw === ""
            ? "—"
            : numeric !== null
              ? formatNumber(numeric, Math.abs(numeric) >= 100 ? 0 : 2)
              : String(raw),
        band: hasBand && feature ? `${formatNumber(feature.p05 as number, 0)} – ${formatNumber(feature.p95 as number, 0)}` : null,
        position,
      };
    });
    const missing = features.filter(
      (feature) =>
        application[feature.name] === undefined ||
        application[feature.name] === null ||
        application[feature.name] === "",
    ).length;
    return {
      fields,
      missing,
      total: features.length || catalog?.profile.input_count || 121,
    };
  }, [application, catalog]);

  const transactionSignals = useMemo(
    () =>
      (history ?? []).map((record, index) => {
        const names = catalog?.transaction.features.map((feature) => feature.name) ?? [];
        const missing = names.length
          ? names.filter(
              (name) => record[name] === null || record[name] === undefined || record[name] === "",
            ).length
          : Object.values(record).filter((value) => value === null || value === undefined || value === "").length;
        return {
          month: asNumber(record.MONTHS_BALANCE) ?? index - (history?.length ?? 0),
          balance: asNumber(record.AMT_BALANCE),
          limit: asNumber(record.AMT_CREDIT_LIMIT_ACTUAL),
          payment: asNumber(record.AMT_PAYMENT_TOTAL_CURRENT) ?? asNumber(record.AMT_PAYMENT_CURRENT),
          drawings: asNumber(record.AMT_DRAWINGS_CURRENT),
          dpd: asNumber(record.SK_DPD),
          dpdDef: asNumber(record.SK_DPD_DEF),
          missing,
        };
      }),
    [history, catalog],
  );

  async function loadScenario(id: string) {
    setBusy("scenario");
    setError(null);
    try {
      const detail = await api.scenario(id);
      const cleanApplication = { ...detail.application };
      delete cleanApplication.TARGET;
      setApplication(cleanApplication);
      setHistory(detail.transaction_history ?? null);
      setScenarioId(id);
      setSyntheticMetadata(null);
      setNotice(`Loaded ${detail.title}. Model outputs are computed only when you run the assessment.`);
      setTab("applicant");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Scenario could not be loaded.");
    } finally {
      setBusy(null);
    }
  }

  async function generateProfile() {
    const effectiveSeed = resolveGenerationSeed(seed, seedLocked);
    setBusy("profile");
    setError(null);
    try {
      const response = await api.syntheticProfile({ seed: effectiveSeed, risk_bias: riskBias, applicant_id: null });
      setApplication(response.application);
      setSyntheticMetadata(response.metadata);
      setSeed(effectiveSeed);
      setScenarioId("");
      setNotice(`Synthetic application generated from training-only metadata with seed ${effectiveSeed}. No TARGET value was used.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Synthetic application failed.");
    } finally {
      setBusy(null);
    }
  }

  async function generateHistory() {
    setBusy("history");
    setError(null);
    try {
      const response = await api.syntheticHistory({ seed, months, risk_bias: riskBias, applicant_id: null });
      setHistory(response.history);
      setSelectedMonth(0);
      setTransactionPreview(null);
      setSyntheticMetadata(response.metadata);
      setNotice(`Generated ${response.history.length} coherent monthly records from training-only statistics.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Synthetic history failed.");
    } finally {
      setBusy(null);
    }
  }

  async function previewProfile() {
    const generation = profilePreviewGeneration.current;
    const requested = application;
    setBusy("profile-preview");
    setError(null);
    try {
      const response = await api.previewProfile(requested);
      if (shouldApplyPreview(generation, profilePreviewGeneration.current)) setProfilePreview(response);
    } catch (err) {
      if (shouldApplyPreview(generation, profilePreviewGeneration.current)) {
        setError(err instanceof Error ? err.message : "Profile preprocessing preview failed.");
      }
    } finally {
      setBusy(null);
    }
  }

  async function previewTransactions() {
    const generation = transactionPreviewGeneration.current;
    const requested = history;
    setBusy("transaction-preview");
    setError(null);
    try {
      const response: PreviewTransactionResponse =
        requested && requested.length > 0
          ? await api.previewTransaction(requested)
          : { status: "no_history", metadata: { has_history: false } };
      if (shouldApplyPreview(generation, transactionPreviewGeneration.current)) setTransactionPreview(response);
    } catch (err) {
      if (shouldApplyPreview(generation, transactionPreviewGeneration.current)) {
        setError(err instanceof Error ? err.message : "Transaction preprocessing preview failed.");
      }
    } finally {
      setBusy(null);
    }
  }

  function updateFeature(name: string, value: string, type: "numeric" | "categorical") {
    setApplication((current) => {
      const next = { ...current };
      if (value === "") {
        delete next[name];
      } else {
        next[name] = type === "numeric" ? Number(value) : value;
      }
      return next;
    });
  }

  function updateMonthField(index: number, name: string, value: string) {
    setHistory((current) => {
      if (!current) return current;
      const next = current.map((row) => ({ ...row }));
      const numeric = asNumber(value);
      next[index][name] = value === "" ? null : numeric !== null ? numeric : value;
      return next;
    });
    setTransactionPreview(null);
  }

  function addMonth() {
    setHistory((current) => {
      if (!current || current.length === 0) return [{ MONTHS_BALANCE: -1, SK_ID_CURR: application.SK_ID_CURR ?? null }];
      const oldest = current[0];
      const month = asNumber(oldest.MONTHS_BALANCE);
      const clone = { ...oldest, MONTHS_BALANCE: month === null ? -current.length - 1 : month - 1 };
      return [clone, ...current];
    });
    setTransactionPreview(null);
  }

  function removeMonth(index: number) {
    setHistory((current) => {
      if (!current) return current;
      const next = current.filter((_, itemIndex) => itemIndex !== index);
      return next.length > 0 ? next : null;
    });
    setSelectedMonth(0);
    setTransactionPreview(null);
  }

  async function runAssessment(label?: string) {
    setRunning(true);
    setError(null);
    setResult(null);
    try {
      let payload: JsonRecord;
      let requestLabel = label ?? "Custom request";
      if (inputMode === "custom") {
        const parsed: unknown = JSON.parse(customText);
        if (!isRecord(parsed)) throw new Error("Custom payload must be a JSON object.");
        assertNoTarget(parsed);
        payload = parsed;
      } else {
        if (Object.keys(application).length === 0) throw new Error("Applicant data is not ready.");
        assertNoTarget(application);
        if (history) assertNoTarget(history);
        payload = {
          applicant_id: asNumber(application.SK_ID_CURR),
          applicant_data: application,
          transaction_history: history,
          explanation_enabled: true,
        };
        requestLabel = label ?? (scenarioId ? `Scenario ${scenarioId}` : "Applicant Studio");
      }
      const evaluation = await api.evaluatePayload(payload);
      setResult(evaluation);
      onAssessment({
        id: makeId(),
        label: requestLabel,
        createdAt: new Date().toISOString(),
        result: evaluation,
        request: payload as EvaluationPayload,
      });
      setTab("result");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Assessment failed.");
    } finally {
      setRunning(false);
    }
  }

  async function runFirstScenario() {
    if (!scenarios[0]) return;
    setRunning(true);
    setError(null);
    try {
      const evaluation = await api.evaluateScenario(scenarios[0].id);
      setResult(evaluation);
      onAssessment({
        id: makeId(),
        label: `Demo ${scenarios[0].id}`,
        createdAt: new Date().toISOString(),
        result: evaluation,
        request: {
          applicant_id: scenarios[0].applicant_id,
          applicant_data: {},
          transaction_history: null,
          source_label: scenarios[0].id,
        },
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo assessment failed.");
    } finally {
      setRunning(false);
    }
  }

  const selectedRecord = history?.[selectedMonth];
  const chartData = transactionRows.map((row) => ({
    month: String(row.month),
    balance: row.balance,
    limit: row.limit,
    payment: row.payment,
    dpd: row.dpd,
  }));

  const executionWarnings = result
    ? [
        ...result.warnings,
        ...(
          [
            ["Intake validation", result.application_validation],
            ["Profile Agent", result.profile_assessment],
            ["Transaction Agent", result.transaction_assessment],
            ["Decision Agent", result.final_decision],
          ] as Array<[string, { warnings?: string[] }]>
        ).flatMap(([name, stage]) => (stage.warnings ?? []).map((warning) => `${name}: ${warning}`)),
      ]
    : [];

  return (
    <div>
      <PageIntro
        index="02"
        title="Build inputs, inspect preprocessing, then run the real workflow"
        description="Applicant Studio exposes all 121 profile fields; the Transaction Laboratory exposes the exact 26-feature monthly schema. Generation uses training-only metadata, and no TARGET value is ever available to the interface."
        aside={
          <div className="tag tag-accent">
            {filledCount}/{catalog?.profile.input_count ?? 121} applicant fields set
          </div>
        }
      />

      <Tabs
        items={[
          { key: "applicant", label: "Applicant Studio" },
          { key: "transactions", label: "Transaction Laboratory" },
          { key: "result", label: "Assessment Workspace" },
        ]}
        value={tab}
        onChange={setTab}
      />

      {error && (
        <div className="mt-6">
          <StateNote kind="error" title="Request failed">{error}</StateNote>
        </div>
      )}
      {notice && (
        <div className="mt-6">
          <StateNote kind="success">{notice}</StateNote>
        </div>
      )}

      <div className="pt-7">
        {tab === "applicant" && (
          <div className="grid gap-6 xl:grid-cols-[320px_minmax(0,1fr)]">
            <div className="space-y-5">
              <Panel eyebrow="Input source" title="Choose an applicant">
                <Field label="Preserved demo applicant">
                  <select className="input" value={scenarioId} onChange={(event) => void loadScenario(event.target.value)} disabled={busy === "scenario"}>
                    <option value="">Select a preserved applicant…</option>
                    {scenarios.map((scenario) => (
                      <option key={scenario.id} value={scenario.id}>
                        {scenario.applicant_id} · {scenario.has_transaction_history ? "with history" : "no history"}
                      </option>
                    ))}
                  </select>
                </Field>
                <div className="my-5 rule" />
                <p className="eyebrow">Training-only generator</p>
                <div className="mt-3 grid grid-cols-2 gap-3">
                  <Field label="Seed">
                    <input className="input input-mono" type="number" value={seed} onChange={(event) => setSeed(Number(event.target.value))} />
                  </Field>
                  <Field label="Risk bias">
                    <input className="input input-mono" type="number" step="0.1" min="-1" max="1" value={riskBias} onChange={(event) => setRiskBias(Number(event.target.value))} />
                  </Field>
                </div>
                <div className="mt-3">
                  <Toggle
                    checked={seedLocked}
                    onChange={setSeedLocked}
                    label="Lock seed for reproducibility"
                    description="Reuse the exact displayed seed on every click. Turn off to advance automatically."
                  />
                </div>
                <button type="button" className="btn mt-4 w-full" onClick={() => void generateProfile()} disabled={busy === "profile"}>
                  <RefreshCw className="size-3.5" /> Generate synthetic applicant
                </button>
                {syntheticMetadata && (
                  <p className="muted mt-3 text-[11px] leading-relaxed">
                    Source: {String(syntheticMetadata.source ?? "training metadata")} · seed {String(syntheticMetadata.seed ?? "—")}
                  </p>
                )}
                <div className="my-5 rule" />
                <div className="flex gap-2">
                  <button type="button" className={`btn flex-1 ${inputMode === "studio" ? "btn-primary" : ""}`} onClick={() => setInputMode("studio")}>Studio</button>
                  <button type="button" className={`btn flex-1 ${inputMode === "custom" ? "btn-primary" : ""}`} onClick={() => setInputMode("custom")}>Custom JSON</button>
                </div>
              </Panel>

              <Panel eyebrow="Run" title="Evaluate this input">
                <button type="button" className="btn btn-primary w-full" onClick={() => void runAssessment()} disabled={running}>
                  <Play className="size-3.5" /> {running ? "Running agents…" : "Run assessment"}
                </button>
                <p className="muted mt-3 text-[11px] leading-relaxed">
                  History currently attached: {history ? `${history.length} month${history.length === 1 ? "" : "s"}` : "none → documented no_history branch"}
                </p>
                <button type="button" className="btn mt-3 w-full" onClick={() => setTab("transactions")}>
                  Edit transaction history
                </button>
              </Panel>

              <Panel eyebrow="Boundary" title="No label, no silent repair">
                <p className="muted text-xs leading-relaxed">
                  Empty numeric fields are left unset so the fitted imputer handles them. The sentinel 365243 is
                  converted by the saved pipeline. Outside-range values are warnings, not automatic corrections.
                </p>
              </Panel>
            </div>

            <div className="min-w-0 space-y-5">
              <Panel
                eyebrow="Applicant readout"
                title="Current applicant, from real input values"
                action={<span className="tag tag-accent">{filledCount}/{applicantSummary.total} fields set</span>}
              >
                <div className="grid gap-x-7 gap-y-4 sm:grid-cols-2">
                  {applicantSummary.fields.map((field) => (
                    <div key={field.name} className="min-w-0">
                      <div className="flex items-baseline justify-between gap-3">
                        <p className="label truncate">{field.name}</p>
                        <p className="mono text-[0.85rem] font-semibold">{field.value}</p>
                      </div>
                      {field.band && (
                        <>
                          <div className="relative mt-2 h-1.5 rounded-full bg-[var(--surface-3)]">
                            {field.position !== null && (
                              <span
                                className="absolute top-0 size-1.5 rounded-full bg-[var(--accent)]"
                                style={{ left: `${Math.round(field.position * 100)}%` }}
                                aria-hidden
                              />
                            )}
                          </div>
                          <p className="faint mt-1.5 text-[0.78rem]">training p05–p95 · {field.band}</p>
                        </>
                      )}
                    </div>
                  ))}
                </div>
                <div className="mt-5 flex flex-wrap items-center gap-3 border-t border-[var(--line)] pt-4">
                  <span className="tag">
                    {applicantSummary.total - applicantSummary.missing} / {applicantSummary.total} fields populated
                  </span>
                  <span className="muted text-[0.78rem]">
                    {syntheticMetadata
                      ? `Generated from ${String(syntheticMetadata.source ?? "training metadata")} · seed ${String(syntheticMetadata.seed ?? "—")} · bias ${String(syntheticMetadata.risk_bias ?? 0)}`
                      : "Values shown are the current editor contents."}
                  </span>
                </div>
                <p className="faint mt-2.5 text-[0.78rem] leading-relaxed">
                  {syntheticMetadata
                    ? String(syntheticMetadata.note ?? "")
                    : "Training reference bands are saved distribution metadata, not model contributions."}
                </p>
              </Panel>

              {inputMode === "studio" ? (
                <Panel
                  eyebrow="121 exact model inputs"
                  title="Applicant field editor"
                  action={
                    <button type="button" className="btn" onClick={() => void previewProfile()} disabled={busy === "profile-preview"}>
                      Preview transformation
                    </button>
                  }
                >
                  <div className="mb-5 flex flex-wrap items-center gap-3">
                    <Toggle checked={advanced} onChange={setAdvanced} label="Advanced exact-name mode" description="Show one flat, searchable table of all exact input names." />
                    <div className="ml-auto flex flex-wrap gap-2">
                      {!advanced && (
                        <select className="input w-auto" value={group} onChange={(event) => setGroup(event.target.value)}>
                          {groups.map((item) => <option key={item}>{item}</option>)}
                        </select>
                      )}
                      <input className="input input-mono w-56" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search exact field" />
                    </div>
                  </div>

                  {profilePreview && (
                    <div className="mb-5 border border-[var(--line)] bg-[var(--surface-2)] p-4">
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <p className="eyebrow">Fitted preprocessing result</p>
                        <p className="mono text-[11px]">
                          {profilePreview.input_count} in → {profilePreview.transformed_count} out · {profilePreview.sparse ? "sparse" : "dense"}
                        </p>
                      </div>
                      <div className="mt-3 grid gap-x-6 gap-y-1 sm:grid-cols-2 lg:grid-cols-3">
                        {profilePreview.sample_features.slice(0, 12).map((item) => (
                          <div key={item.feature} className="flex justify-between gap-3 border-b border-[var(--line)] py-1 font-mono text-[10px]">
                            <span className="truncate text-[var(--muted)]">{item.feature}</span>
                            <span>{formatNumber(item.value, 4)}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="scroll-region border border-[var(--line)]">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Exact name</th>
                          <th>Type</th>
                          <th>Description</th>
                          <th>Value</th>
                          <th>Warnings</th>
                        </tr>
                      </thead>
                      <tbody>
                        {visibleFeatures.map((feature) => {
                          const warnings = featureWarnings(feature, application[feature.name]);
                          return (
                            <tr key={feature.name}>
                              <td className="mono whitespace-nowrap">{feature.name}</td>
                              <td className="mono">{feature.type}</td>
                              <td className="muted max-w-xs">{feature.description}</td>
                              <td className="min-w-[130px]">
                                {feature.type === "numeric" ? (
                                  <input
                                    aria-label={feature.name}
                                    className="input input-mono"
                                    type="number"
                                    step="any"
                                    value={numericInput(application[feature.name])}
                                    onChange={(event) => updateFeature(feature.name, event.target.value, "numeric")}
                                  />
                                ) : (
                                  <select
                                    aria-label={feature.name}
                                    className="input input-mono"
                                    value={String(application[feature.name] ?? "MISSING")}
                                    onChange={(event) => updateFeature(feature.name, event.target.value, "categorical")}
                                  >
                                    <option value="MISSING">MISSING</option>
                                    {(feature.categories ?? []).map((category) => (
                                      <option key={String(category)} value={String(category)}>{String(category)}</option>
                                    ))}
                                    {application[feature.name] !== undefined && !(feature.categories ?? []).map(String).includes(String(application[feature.name])) && String(application[feature.name]) !== "MISSING" && (
                                      <option value={String(application[feature.name])}>{String(application[feature.name])}</option>
                                    )}
                                  </select>
                                )}
                                {feature.type === "numeric" && typeof feature.p05 === "number" && typeof feature.p95 === "number" && (
                                  <p className="faint mono mt-1 text-[9px]">train p05–p95: {formatNumber(feature.p05, 1)} … {formatNumber(feature.p95, 1)}</p>
                                )}
                              </td>
                              <td>
                                {warnings.length > 0 ? (
                                  <span className="tag tag-warning" title={warnings.join(" ")}>{warnings.length}</span>
                                ) : (
                                  <span className="tag tag-positive">ok</span>
                                )}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                    {visibleFeatures.length === 0 && <p className="p-6 text-center text-xs text-[var(--muted)]">No fields match this filter.</p>}
                  </div>
                </Panel>
              ) : (
                <Panel
                  eyebrow="Exact request contract"
                  title="Custom JSON assessment"
                  action={
                    <button type="button" className="btn" onClick={() => setCustomText(JSON.stringify({
                      applicant_id: asNumber(application.SK_ID_CURR),
                      applicant_data: application,
                      transaction_history: history,
                      explanation_enabled: true,
                    }, null, 2))}>
                      <Copy className="size-3.5" /> Load current input
                    </button>
                  }
                >
                  <textarea
                    aria-label="Custom evaluation request"
                    className="input input-mono h-[520px] resize-y leading-relaxed"
                    value={customText}
                    onChange={(event) => setCustomText(event.target.value)}
                    spellCheck={false}
                  />
                  <div className="mt-4 flex flex-wrap items-center gap-3">
                    <button type="button" className="btn btn-primary" onClick={() => void runAssessment("Custom JSON request")} disabled={running}>
                      <Braces className="size-3.5" /> Run custom request
                    </button>
                    <p className="muted text-[11px]">
                      Accepts the documented evaluate payload. TARGET is rejected before the request is sent.
                    </p>
                  </div>
                </Panel>
              )}
            </div>
          </div>
        )}

        {tab === "transactions" && (
          <div className="space-y-6">
            <Panel eyebrow="Training-only generation" title="Monthly history controls">
              <div className="grid gap-4 sm:grid-cols-4">
                <Field label="Seed"><input className="input input-mono" type="number" value={seed} onChange={(event) => setSeed(Number(event.target.value))} /></Field>
                <Field label="Months"><input className="input input-mono" type="number" min={1} max={96} value={months} onChange={(event) => setMonths(Number(event.target.value))} /></Field>
                <Field label="Risk bias"><input className="input input-mono" type="number" min={-1} max={1} step={0.1} value={riskBias} onChange={(event) => setRiskBias(Number(event.target.value))} /></Field>
                <div className="flex items-end">
                  <button type="button" className="btn w-full" onClick={() => void generateHistory()} disabled={busy === "history"}>
                    <RefreshCw className="size-3.5" /> Generate history
                  </button>
                </div>
              </div>
              <div className="mt-5 grid gap-4 md:grid-cols-2">
                <Toggle
                  checked={history === null}
                  onChange={(checked) => setHistory(checked ? null : [])}
                  label="No transaction history"
                  description="Sends the documented no_history branch instead of a fabricated zero-history score."
                />
                <div className="flex flex-wrap items-center gap-2">
                  <button type="button" className="btn" onClick={addMonth}><Plus className="size-3.5" /> Add month</button>
                  <button type="button" className="btn" onClick={() => void previewTransactions()} disabled={busy === "transaction-preview"}>
                    Preview exact preprocessing
                  </button>
                </div>
              </div>
            </Panel>

            <div className="grid gap-6 xl:grid-cols-[minmax(0,1.3fr)_minmax(320px,0.7fr)]">
              <Panel
                eyebrow={`${history?.length ?? 0} records · max ${catalog?.transaction.max_sequence_length ?? 96}`}
                title="Chronological record inspector"
                action={<span className="tag">26 features per month</span>}
              >
                {!history || history.length === 0 ? (
                  <EmptyState title="No history attached">Generate a synthetic history or load a preserved applicant with history.</EmptyState>
                ) : (
                  <>
                    <div className="scroll-region border border-[var(--line)]">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Month</th><th>Balance</th><th>Limit</th><th>Payment</th><th>Drawings</th><th>DPD</th><th />
                          </tr>
                        </thead>
                        <tbody>
                          {transactionRows.map((row) => (
                            <tr key={row.index} className={selectedMonth === row.index ? "bg-[var(--accent-soft)]" : ""}>
                              <td className="mono">{row.month}</td>
                              <td className="mono">{formatNumber(row.balance, 2)}</td>
                              <td className="mono">{formatNumber(row.limit, 2)}</td>
                              <td className="mono">{formatNumber(row.payment, 2)}</td>
                              <td className="mono">{formatNumber(row.drawings, 2)}</td>
                              <td className="mono">{row.dpd ?? "—"}</td>
                              <td className="flex gap-1">
                                <button type="button" className="btn px-2 py-1 text-[10px]" onClick={() => setSelectedMonth(row.index)}>Edit</button>
                                <button type="button" className="btn px-2 py-1 text-[10px]" aria-label={`Remove month ${row.month}`} onClick={() => removeMonth(row.index)}><Trash2 className="size-3" /></button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                    {selectedRecord && (
                      <div className="mt-5 border-t border-[var(--line)] pt-5">
                        <div className="flex flex-wrap items-center justify-between gap-3">
                          <p className="eyebrow">Edit month {String(selectedRecord.MONTHS_BALANCE ?? selectedMonth)} · all 26 features</p>
                          <span className="tag">{catalog?.transaction.features.filter((feature) => feature.log_transform).length} signed-log fields</span>
                        </div>
                        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                          {(catalog?.transaction.features ?? []).map((feature) => (
                            <Field key={feature.name} label={feature.name} hint={feature.description}>
                              <input
                                className="input input-mono"
                                type="number"
                                step="any"
                                value={numericInput(selectedRecord[feature.name])}
                                onChange={(event) => updateMonthField(selectedMonth, feature.name, event.target.value)}
                              />
                            </Field>
                          ))}
                        </div>
                      </div>
                    )}
                  </>
                )}
              </Panel>

              <div className="space-y-6">
                <Panel
                  eyebrow="Monthly signal atlas"
                  title="Four views of the attached sequence"
                  action={<span className="tag">{transactionSignals.length} months · {catalog?.transaction.feature_count ?? 26} features</span>}
                >
                  {transactionSignals.length === 0 ? (
                    <EmptyState title="No records to chart">Generate a history or load a preserved applicant with history.</EmptyState>
                  ) : (
                    <>
                      <p className="muted mb-5 leading-relaxed">
                        Values are plotted directly from the attached monthly records. Delinquency uses the saved
                        SK_DPD fields; missingness counts empty cells across the exact 26-feature schema. No
                        imputation is applied in these views.
                      </p>
                      <div className="grid gap-4 sm:grid-cols-2">
                        <div className="chart-frame">
                          <p className="label">Balance and credit limit</p>
                          <div className="h-44">
                            <ResponsiveContainer width="100%" height="100%">
                              <LineChart data={transactionSignals} margin={{ top: 8, right: 8, bottom: 0, left: -14 }}>
                                <CartesianGrid stroke="var(--line)" vertical={false} />
                                <XAxis dataKey="month" />
                                <YAxis tickFormatter={(value: number) => (Math.abs(value) >= 1000 ? `${Math.round(value / 1000)}k` : String(value))} />
                                <Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", color: "var(--ink)" }} />
                                <Legend />
                                <Line type="monotone" dataKey="balance" name="AMT_BALANCE" stroke="var(--accent)" dot={false} strokeWidth={2} />
                                <Line type="monotone" dataKey="limit" name="AMT_CREDIT_LIMIT_ACTUAL" stroke="var(--accent-blue)" dot={false} strokeWidth={1.5} />
                              </LineChart>
                            </ResponsiveContainer>
                          </div>
                          <p className="chart-caption">Raw currency units per month.</p>
                        </div>

                        <div className="chart-frame">
                          <p className="label">Payments and drawings</p>
                          <div className="h-44">
                            <ResponsiveContainer width="100%" height="100%">
                              <BarChart data={transactionSignals} margin={{ top: 8, right: 8, bottom: 0, left: -14 }}>
                                <CartesianGrid stroke="var(--line)" vertical={false} />
                                <XAxis dataKey="month" />
                                <YAxis tickFormatter={(value: number) => (Math.abs(value) >= 1000 ? `${Math.round(value / 1000)}k` : String(value))} />
                                <Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", color: "var(--ink)" }} />
                                <Legend />
                                <Bar dataKey="payment" name="AMT_PAYMENT_TOTAL_CURRENT" fill="var(--accent)" radius={[3, 3, 0, 0]} />
                                <Bar dataKey="drawings" name="AMT_DRAWINGS_CURRENT" fill="var(--accent-blue)" radius={[3, 3, 0, 0]} />
                              </BarChart>
                            </ResponsiveContainer>
                          </div>
                          <p className="chart-caption">Monthly cash movement, raw units.</p>
                        </div>

                        <div className="chart-frame">
                          <p className="label">Delinquency days</p>
                          <div className="h-44">
                            <ResponsiveContainer width="100%" height="100%">
                              <BarChart data={transactionSignals} margin={{ top: 8, right: 8, bottom: 0, left: -14 }}>
                                <CartesianGrid stroke="var(--line)" vertical={false} />
                                <XAxis dataKey="month" />
                                <YAxis allowDecimals={false} />
                                <Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", color: "var(--ink)" }} />
                                <Legend />
                                <Bar dataKey="dpd" name="SK_DPD" fill="var(--warning)" radius={[3, 3, 0, 0]} />
                                <Bar dataKey="dpdDef" name="SK_DPD_DEF" fill="var(--negative)" radius={[3, 3, 0, 0]} />
                              </BarChart>
                            </ResponsiveContainer>
                          </div>
                          <p className="chart-caption">Days past due as recorded in the sequence.</p>
                        </div>

                        <div className="chart-frame">
                          <p className="label">Missing cells per month</p>
                          <div className="h-44">
                            <ResponsiveContainer width="100%" height="100%">
                              <BarChart data={transactionSignals} margin={{ top: 8, right: 8, bottom: 0, left: -14 }}>
                                <CartesianGrid stroke="var(--line)" vertical={false} />
                                <XAxis dataKey="month" />
                                <YAxis allowDecimals={false} />
                                <Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", color: "var(--ink)" }} />
                                <Bar dataKey="missing" name="empty fields" fill="var(--accent-blue)" radius={[3, 3, 0, 0]} />
                              </BarChart>
                            </ResponsiveContainer>
                          </div>
                          <p className="chart-caption">Count of unset fields before fitted imputation.</p>
                        </div>
                      </div>

                      <details className="trace-row mt-5">
                        <summary>Focus one exact feature series</summary>
                        <div className="trace-body">
                          <select className="input mb-4 w-auto" value={chartMetric} onChange={(event) => setChartMetric(event.target.value)}>
                            <option value="AMT_BALANCE">AMT_BALANCE</option>
                            <option value="AMT_PAYMENT_TOTAL_CURRENT">AMT_PAYMENT_TOTAL_CURRENT</option>
                            <option value="AMT_DRAWINGS_CURRENT">AMT_DRAWINGS_CURRENT</option>
                            <option value="SK_DPD">SK_DPD</option>
                          </select>
                          <div className="h-56">
                            <ResponsiveContainer width="100%" height="100%">
                              <LineChart data={chartData} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
                                <CartesianGrid stroke="var(--line)" vertical={false} />
                                <XAxis dataKey="month" />
                                <YAxis />
                                <Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", color: "var(--ink)" }} />
                                <Line type="monotone" dataKey={chartMetric} stroke="var(--accent)" dot={false} strokeWidth={2} />
                              </LineChart>
                            </ResponsiveContainer>
                          </div>
                        </div>
                      </details>
                    </>
                  )}
                </Panel>

                <Panel eyebrow="Fitted transform" title="Original vs transformed preview">
                  {!transactionPreview && <p className="muted text-xs">Run the preprocessing preview to inspect signed-log, scaling, imputation and padding.</p>}
                  {transactionPreview?.status === "no_history" && <StateNote kind="info">No history → sequence length 0. The coordinator uses the documented branch.</StateNote>}
                  {transactionPreview?.status === "ok" && (
                    <div className="space-y-4">
                      <div className="grid grid-cols-2 gap-3">
                        <KeyValue label="Sequence" value={`${transactionPreview.sequence_shape?.join(" × ")} float32`} />
                        <KeyValue label="Truncated" value={String(Boolean(transactionPreview.metadata.truncated_to_max_length))} />
                      </div>
                      <div className="border border-[var(--line)]">
                        <table className="data-table">
                          <thead><tr><th>Feature</th><th>Original values</th><th>Transformed values</th></tr></thead>
                          <tbody>
                            {(transactionPreview.comparisons ?? []).map((series) => (
                              <tr key={series.name}>
                                <td className="mono">{series.name}</td>
                                <td className="mono text-[10px]">{series.original.map((value) => value === null ? "∅" : formatNumber(value, 1)).join(" · ")}</td>
                                <td className="mono text-[10px]">{series.transformed.map((value) => formatNumber(value, 3)).join(" · ")}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                      {transactionPreview.sequence && transactionPreview.feature_names && (
                        <div>
                          <p className="label">Final GRU sequence sample · first two months, first eight features</p>
                          <pre className="mono overflow-x-auto border border-[var(--line)] bg-[var(--surface-2)] p-3 text-[10px]">
                            {JSON.stringify(transactionPreview.sequence.slice(0, 2).map((row) => row.slice(0, 8)), null, 2)}
                          </pre>
                          <p className="faint mt-2 text-[10px]">Feature order: {transactionPreview.feature_names.slice(0, 8).join(", ")} …</p>
                        </div>
                      )}
                      {transactionPreview.padding && (
                        <div className="soft-note">
                          Padding target {transactionPreview.padding.padded_shape.join(" × ")} with {transactionPreview.padding.pad_value} · {transactionPreview.padding.pad_rows} leading pad rows would be added for the GRU batch.
                        </div>
                      )}
                    </div>
                  )}
                </Panel>
              </div>
            </div>
          </div>
        )}

        {tab === "result" && (
          <div className="space-y-6">
            {!result ? (
              <>
                <EmptyState title="No assessment in this view">
                  Run an assessment from Applicant Studio, or evaluate the first preserved scenario.
                </EmptyState>
                <button type="button" className="btn btn-primary" onClick={() => void runFirstScenario()} disabled={running || scenarios.length === 0}>
                  <Activity className="size-3.5" /> Evaluate {scenarios[0]?.id ?? "demo scenario"}
                </button>
              </>
            ) : (
              <>
                <Panel eyebrow="Execution chain" title="Three stages, three distinct outputs" action={<span className="tag">returned by the coordinator</span>}>
                  <div className="grid gap-4 lg:grid-cols-3">
                    {[
                      { name: "01 · Profile Random Forest", data: result.profile_assessment, note: "Profile agent output" },
                      { name: "02 · Transaction GRU", data: result.transaction_assessment, note: "Transaction agent output" },
                      { name: "03 · Decision Logistic Regression", data: result.final_decision, note: "Final model output" },
                    ].map((stage, index) => {
                      const noHistory =
                        index === 1 &&
                        (stage.data.status === "no_history" ||
                          stage.data.has_history === false ||
                          stage.data.has_transaction_history === false);
                      return (
                        <div key={stage.name} className="chain-step" data-emphasis={index === 2}>
                          <p className="eyebrow">{stage.name}</p>
                          <p className="mt-2.5 text-xl font-semibold tracking-tight">
                            {noHistory ? "No history" : formatPercent(stage.data.default_probability, 4)}
                          </p>
                          {noHistory ? (
                            <p className="muted mt-2.5 text-[0.8rem] leading-relaxed">
                              Documented no-history branch; no GRU probability was produced.
                            </p>
                          ) : (
                            <div className="mt-4">
                              <ProbabilityBar value={stage.data.default_probability} threshold={stage.data.threshold} />
                            </div>
                          )}
                          <div className="mt-4 flex flex-wrap gap-2">
                            <span className="tag">{stage.data.status ?? "—"}</span>
                            {typeof stage.data.threshold === "number" && (
                              <span className="tag">τ {formatNumber(stage.data.threshold, 6)}</span>
                            )}
                            {stage.data.risk_label && <span className="tag">{stage.data.risk_label}</span>}
                          </div>
                          <p className="faint mt-3 text-[0.78rem]">{stage.note}</p>
                        </div>
                      );
                    })}
                  </div>
                  <p className="muted mt-5 text-[0.82rem] leading-relaxed">
                    The Decision LR consumes the two agent probabilities and the history flag
                    {catalog?.decision.feature_order?.length
                      ? ` (${catalog.decision.feature_order.join(", ")})`
                      : ""}
                    . This panel reports returned outputs; it does not recompute scores or infer feature
                    contributions.
                  </p>
                  <div className="mt-5 grid gap-4 border-t border-[var(--line)] pt-5 sm:grid-cols-3">
                    <KeyValue label="Intake status" value={result.application_validation.status} mono={false} />
                    <KeyValue
                      label="Profile fields validated"
                      value={Object.keys(
                        (result.application_validation as { validated_profile_features?: JsonRecord })
                          .validated_profile_features ?? {},
                      ).length}
                    />
                    <KeyValue label="History months" value={result.transaction_assessment.sequence_length ?? "0 / no history"} />
                  </div>
                </Panel>

                <Panel eyebrow={`status · ${result.evaluation_status}`} title="Four outputs that must not be confused">
                  <div className="grid gap-4 md:grid-cols-4">
                    <KeyValue label="Model probability" value={formatPercent(result.final_decision.default_probability)} />
                    <KeyValue label="Frozen threshold" value={formatNumber(result.final_decision.threshold, 6)} />
                    <KeyValue label="Threshold classification" value={result.final_decision.risk_label ?? result.final_decision.predicted_class ?? "—"} mono={false} />
                    <KeyValue label="Educational policy" value={recommendationLabel(result.business_recommendation.recommendation)} mono={false} />
                  </div>
                  <div className={`mt-6 inline-flex rounded-lg border px-3 py-1.5 text-[0.8rem] ${toneClasses(recommendationTone(result.business_recommendation.recommendation))}`}>
                    {result.business_recommendation.reason}
                  </div>
                  <p className="muted mt-4 text-[0.8rem] leading-relaxed">
                    Threshold classification comes from the frozen Decision LR operating point. The policy
                    recommendation is a separate, configurable educational layer and is never a lending decision.
                  </p>
                </Panel>

                <div className="grid gap-6 xl:grid-cols-[minmax(0,1.2fr)_minmax(320px,0.8fr)]">
                  <Panel eyebrow="Stage trace" title="Inputs and outputs from the executed workflow">
                    <div className="space-y-3">
                      {[
                        { name: "Intake validation", data: result.application_validation },
                        { name: "Profile Agent", data: result.profile_assessment },
                        { name: "Transaction Agent", data: result.transaction_assessment },
                        { name: "Decision Agent", data: result.final_decision },
                      ].map((stage) => (
                        <details key={stage.name} className="trace-row" open={stage.name === "Decision Agent"}>
                          <summary>{stage.name}</summary>
                          <div className="trace-body">
                            <ProbabilityBar value={stage.data.default_probability} threshold={stage.data.threshold} label="Probability and threshold" />
                            <pre className="mono mt-4 overflow-x-auto text-[0.78rem] leading-relaxed text-[var(--muted)]">
                              {JSON.stringify(stage.data, null, 2)}
                            </pre>
                          </div>
                        </details>
                      ))}
                    </div>
                  </Panel>

                  <div className="space-y-6">
                    <Panel eyebrow="Statuses & warnings" title="Execution trace">
                      <div className="space-y-2">
                        {Object.entries(result.statuses).map(([key, value]) => (
                          <div key={key} className="flex items-center justify-between gap-3 border-b border-[var(--line)] pb-2 text-xs">
                            <span className="muted mono">{key}</span>
                            <span className="mono">{value}</span>
                          </div>
                        ))}
                      </div>
                      {executionWarnings.length === 0 ? (
                        <p className="muted mt-4 text-[0.82rem]">No warnings from this execution.</p>
                      ) : (
                        <ul className="mt-4 space-y-2">
                          {executionWarnings.map((warning, index) => (
                            <li key={index} className="soft-note">{warning}</li>
                          ))}
                        </ul>
                      )}
                    </Panel>

                    <Panel eyebrow="Explanation" title={`${result.explanation.status} · ${result.explanation.source ?? "unknown"}`}>
                      <p className="text-sm leading-relaxed">{result.explanation.summary ?? "No explanation was produced."}</p>
                      <button type="button" className="btn mt-5 w-full" onClick={() => onNavigate("assistant")}>
                        Continue in Intelligence Assistant <ArrowRight className="size-3.5" />
                      </button>
                    </Panel>
                  </div>
                </div>

                <Panel eyebrow="Frozen snapshot" title="Technical record and raw response">
                  <details className="trace-row">
                    <summary>Technical notes</summary>
                    <div className="trace-body space-y-3 text-[0.82rem] leading-relaxed">
                      <p className="muted">
                        Thresholds were selected on validation data and frozen before test evaluation. This view
                        reports the returned scores, statuses and policy output exactly as the backend produced them.
                      </p>
                      <p className="muted">
                        No feature contributions, causal explanations or independent model evidence are inferred
                        here. Raw stage inputs and outputs are available in the execution trace above.
                      </p>
                      {catalog?.decision.threshold_rule && (
                        <p className="muted">Selection rule: {catalog.decision.threshold_rule}</p>
                      )}
                    </div>
                  </details>
                  <details className="trace-row mt-4">
                    <summary>Show raw assessment JSON</summary>
                    <div className="trace-body">
                      <pre className="mono scroll-region overflow-auto rounded-lg bg-[var(--surface-2)] p-4 text-[0.78rem] leading-relaxed">
                        {JSON.stringify(result, null, 2)}
                      </pre>
                    </div>
                  </details>
                </Panel>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
