import { useEffect, useRef, useState } from "react";
import { Activity, CircleCheck, CircleX, RefreshCw, Radar, Settings2 } from "lucide-react";
import { api } from "../api";
import { Field, KeyValue, PageIntro, Panel, StateNote, Toggle } from "../components/ui";
import type {
  AgentDiagnostics,
  AppPreferences,
  CatalogResponse,
  DiagnosticsResponse,
  HealthResponse,
  RuntimeConfig,
} from "../types";

type ProbeAction = "initial" | "refresh" | "llm";
type ProbeResult = { label: string; at: string; status: string };

interface SystemPageProps {
  health: HealthResponse | null;
  config: RuntimeConfig | null;
  catalog: CatalogResponse | null;
  preferences: AppPreferences;
  onPreferences: (next: Partial<AppPreferences>) => void;
}

function readinessTone(agent: AgentDiagnostics | undefined): "positive" | "warning" | "negative" {
  if (!agent) return "warning";
  if (agent.inference_ready) return "positive";
  if (agent.artifact_ready || agent.preprocessing_ready) return "warning";
  return "negative";
}

function StatusLine({ label, value, good }: { label: string; value: boolean | string; good?: boolean }) {
  const tone = typeof value === "boolean" ? (value ? "positive" : "negative") : good === true ? "positive" : good === false ? "negative" : "warning";
  return (
    <div className="flex items-center justify-between gap-3 border-b border-[var(--line)] py-2 text-xs">
      <span className="muted">{label}</span>
      <span className="flex items-center gap-2 font-mono">
        {typeof value === "boolean" ? (value ? "yes" : "no") : value}
        <span className="signal-dot" data-tone={tone} />
      </span>
    </div>
  );
}

export default function SystemPage({
  health,
  config,
  catalog,
  preferences,
  onPreferences,
}: SystemPageProps) {
  const [diagnostics, setDiagnostics] = useState<DiagnosticsResponse | null>(null);
  const [busy, setBusy] = useState<ProbeAction | null>("initial");
  const [lastAction, setLastAction] = useState<ProbeResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const inFlight = useRef(false);

  async function loadDiagnostics(action: ProbeAction) {
    if (inFlight.current) return;
    inFlight.current = true;
    setBusy(action);
    setError(null);
    try {
      const next = await api.diagnostics(action === "refresh", action === "llm");
      setDiagnostics(next);
      if (action !== "initial") {
        setLastAction({
          label: action === "refresh" ? "Probes refreshed" : "LLM provider probed",
          at: new Date().toISOString(),
          status: next.llm.reachability,
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Diagnostics could not be loaded.");
    } finally {
      inFlight.current = false;
      setBusy(null);
    }
  }

  useEffect(() => {
    void loadDiagnostics("initial");
  }, []);

  const agents = diagnostics?.agents;
  const llm = diagnostics?.llm;

  return (
    <div>
      <PageIntro
        index="SYS"
        title="System status and preferences"
        description="Presence is not readiness. This workspace separates files on disk from artifacts that actually loaded and completed inference, and it reports the explanation provider only after a live probe."
        aside={
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              className="btn"
              onClick={() => void loadDiagnostics("refresh")}
              disabled={busy !== null}
              aria-busy={busy === "refresh"}
            >
              <RefreshCw className="size-3.5" /> {busy === "refresh" ? "Refreshing…" : "Refresh probes"}
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => void loadDiagnostics("llm")}
              disabled={busy !== null}
              aria-busy={busy === "llm"}
            >
              <Radar className="size-3.5" /> {busy === "llm" ? "Probing…" : "Probe LLM provider"}
            </button>
          </div>
        }
      />

      {(error || lastAction) && (
        <div className="mb-6 space-y-3">
          {error && <StateNote kind="error">{error}</StateNote>}
          {lastAction && (
            <StateNote kind="success" title={lastAction.label}>
              Completed at {lastAction.at} · provider status: {lastAction.status}
            </StateNote>
          )}
        </div>
      )}

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.25fr)_minmax(320px,0.75fr)]">
        <div className="space-y-6">
          <Panel eyebrow="API" title="Connectivity and runtime configuration">
            <div className="grid gap-6 md:grid-cols-2">
              <div>
                <StatusLine label="Health endpoint" value={health?.status === "ok"} />
                <StatusLine label="Config endpoint" value={Boolean(config)} />
                <StatusLine label="Catalog endpoint" value={Boolean(catalog)} />
                <StatusLine label="API version" value={config?.api.version ?? "unavailable"} good={Boolean(config?.api.version)} />
              </div>
              <div>
                <KeyValue label="API title" value={health?.api_title ?? "—"} mono={false} />
                {preferences.showTechnicalIds && (
                  <div className="mt-4"><KeyValue label="Project root" value={config?.api.project_root ?? "—"} /></div>
                )}
                <p className="muted mt-4 text-xs leading-relaxed">
                  CORS origins and secrets are never displayed. The frontend uses the same /api contract as the
                  documented backend.
                </p>
              </div>
            </div>
          </Panel>

          <Panel eyebrow="Live readiness" title="Artifact presence versus inference readiness">
            {(!diagnostics || busy) && (
              <StateNote kind="loading">
                {busy === "refresh"
                  ? "Re-running live agent probes…"
                  : busy === "llm"
                    ? "Probing the explanation provider…"
                    : "Running live agent probes…"}
              </StateNote>
            )}
            {diagnostics && (
              <div className="grid gap-4 lg:grid-cols-3">
                {([
                  { name: "Profile Agent", agent: agents?.profile_agent },
                  { name: "Transaction Agent", agent: agents?.transaction_agent },
                  { name: "Decision Agent", agent: agents?.decision_agent },
                ] as Array<{ name: string; agent?: AgentDiagnostics }>).map(({ name, agent: typed }) => {
                  const tone = readinessTone(typed);
                  return (
                    <div key={name} className="border border-[var(--line)] p-4">
                      <div className="flex items-center justify-between gap-3">
                        <p className="text-sm">{name}</p>
                        <span className={`tag ${tone === "positive" ? "tag-positive" : tone === "negative" ? "tag-negative" : "tag-warning"}`}>
                          {tone === "positive" ? "inference ready" : tone === "warning" ? "partial" : "unavailable"}
                        </span>
                      </div>
                      {typed ? (
                        <div className="mt-4">
                          <StatusLine label="Artifacts present" value={Object.values(typed.artifacts_present).every(Boolean)} />
                          <StatusLine label="Preprocessing loaded" value={typed.preprocessing_ready} />
                          <StatusLine label="Model loaded" value={typed.model_loaded} />
                          <StatusLine label="Inference succeeded" value={typed.inference_ready} />
                          <StatusLine label="Observed status" value={typed.observed_status ?? "not run"} />
                          {typed.error && <p className="mono mt-3 text-[10px] leading-relaxed text-[var(--negative)]">{typed.error}</p>}
                        </div>
                      ) : (
                        <p className="muted mt-4 text-xs">No probe result.</p>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
            {diagnostics && (
              <p className="muted mt-4 text-[11px]">Last probe: {diagnostics.checked_at} · method: {diagnostics.method}</p>
            )}
          </Panel>

          <Panel eyebrow="Explanation provider" title="Configuration is not the same as availability">
            <div className="grid gap-6 md:grid-cols-2">
              <div>
                <StatusLine label="Configured" value={llm?.configured ?? config?.explanation.configured ?? false} />
                <StatusLine label="Provider" value={llm?.provider ?? config?.explanation.provider ?? "none"} />
                <StatusLine label="Model" value={llm?.model ?? config?.explanation.model ?? "none"} />
                <StatusLine label="Base URL" value={llm?.base_url ?? config?.explanation.base_url ?? "none"} />
              </div>
              <div>
                <p className="label">Reachability</p>
                <div className="mt-2 flex flex-wrap items-center gap-3">
                  <span className={`tag ${llm?.reachability === "reachable" ? "tag-positive" : llm?.reachability === "unreachable" ? "tag-negative" : "tag-warning"}`}>
                    {llm?.reachability ?? "not probed"}
                  </span>
                  {llm?.checked_at && <span className="mono text-[10px] text-[var(--muted)]">checked {llm.checked_at}</span>}
                  {lastAction && <span className="mono text-[10px] text-[var(--muted)]">requested {lastAction.at}</span>}
                </div>
                <p className="muted mt-4 text-xs leading-relaxed">
                  {llm?.message ?? "Run a provider probe to test the configured endpoint. Until then, availability is unknown."}
                </p>
                {llm?.available_models && llm.available_models.length > 0 && (
                  <div className="mt-4">
                    <p className="label">Models reported by provider</p>
                    <div className="mono mt-2 flex flex-wrap gap-2 text-[10px]">
                      {llm.available_models.map((model) => <span key={model} className="tag">{model}</span>)}
                    </div>
                  </div>
                )}
              </div>
            </div>
            <div className="soft-note mt-6">
              The application does not assume local Ollama is installed. If no provider is configured or reachable,
              the explanation layer returns a deterministic summary and every deterministic model output remains
              unchanged.
            </div>
          </Panel>
        </div>

        <div className="space-y-6">
          <Panel eyebrow="Appearance" title="Theme and motion">
            <Field label="Color theme">
              <div className="grid grid-cols-3 gap-2">
                {(["light", "dark", "system"] as const).map((theme) => (
                  <button
                    key={theme}
                    type="button"
                    className={`btn ${preferences.theme === theme ? "btn-primary" : ""}`}
                    onClick={() => onPreferences({ theme })}
                  >
                    {theme}
                  </button>
                ))}
              </div>
            </Field>
            <div className="mt-5 space-y-3">
              <Toggle checked={preferences.compact} onChange={(compact) => onPreferences({ compact })} label="Compact density" description="Reduce spacing across the interface." />
              <Toggle checked={preferences.reducedMotion} onChange={(reducedMotion) => onPreferences({ reducedMotion })} label="Reduced motion" description="Disable transitions and animated feedback." />
              <Toggle checked={preferences.showTechnicalIds} onChange={(showTechnicalIds) => onPreferences({ showTechnicalIds })} label="Show technical identifiers" description="Display local paths and artifact identifiers where available." />
            </div>
            <button type="button" className="btn mt-5 w-full" onClick={() => onPreferences({ theme: "dark", compact: false, reducedMotion: false, showTechnicalIds: false })}>
              Reset preferences
            </button>
          </Panel>

          <Panel eyebrow="Catalog sources" title="Saved artifact inventory">
            {catalog ? (
              <div className="space-y-2">
                {Object.entries(catalog.sources).map(([name, path]) => (
                  <div key={name} className="border-b border-[var(--line)] pb-2">
                    <p className="text-xs">{name.replaceAll("_", " ")}</p>
                    {preferences.showTechnicalIds && <p className="mono mt-1 break-all text-[10px] text-[var(--muted)]">{path}</p>}
                  </div>
                ))}
              </div>
            ) : (
              <p className="muted text-xs">Catalog is unavailable.</p>
            )}
          </Panel>

          <Panel eyebrow="Privacy boundary" title="What the platform will not expose">
            <div className="space-y-3 text-xs leading-relaxed">
              <p className="flex gap-2"><CircleX className="mt-0.5 size-3.5 shrink-0 text-[var(--negative)]" /> No training label is accepted, returned, generated, or explained.</p>
              <p className="flex gap-2"><CircleX className="mt-0.5 size-3.5 shrink-0 text-[var(--negative)]" /> No raw dataset rows are served to the browser.</p>
              <p className="flex gap-2"><CircleX className="mt-0.5 size-3.5 shrink-0 text-[var(--negative)]" /> No private model binary is exposed through a public endpoint.</p>
              <p className="flex gap-2"><CircleCheck className="mt-0.5 size-3.5 shrink-0 text-[var(--positive)]" /> Only schema metadata, saved metrics, and allowlisted documentation are public.</p>
            </div>
          </Panel>

          <div className="flex items-center gap-2 text-[11px] text-[var(--muted)]">
            <Activity className="size-3.5" /> Preferences are stored in this browser only.
            <Settings2 className="ml-auto size-3.5" />
          </div>
        </div>
      </div>
    </div>
  );
}
