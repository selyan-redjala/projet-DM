import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { AlertCircle } from "lucide-react";
import { api } from "./api";
import Layout from "./components/Layout";
import type {
  AppPreferences,
  AssessmentRecord,
  CatalogResponse,
  HealthResponse,
  RuntimeConfig,
  ScenarioSummary,
  WorkspaceKey,
} from "./types";
import { cycleTheme, DEFAULT_PREFERENCES, mergePreferences, parsePreferences } from "./preferences";
import { clearAssessments, removeAssessmentById } from "./experimentHelpers";

const DiscoverPage = lazy(() => import("./pages/DiscoverPage"));
const AssessPage = lazy(() => import("./pages/AssessPage"));
const ExplorePage = lazy(() => import("./pages/ExplorePage"));
const ExperimentPage = lazy(() => import("./pages/ExperimentPage"));
const AssistantPage = lazy(() => import("./pages/AssistantPage"));
const SystemPage = lazy(() => import("./pages/SystemPage"));

const WORKSPACES: WorkspaceKey[] = [
  "discover",
  "assess",
  "explore",
  "experiment",
  "assistant",
  "system",
];

function parseWorkspace(hash: string): WorkspaceKey {
  const key = hash.replace(/^#\/?/, "").split("/")[0] as WorkspaceKey;
  return WORKSPACES.includes(key) ? key : "discover";
}

function loadPreferences(): AppPreferences {
  try {
    return parsePreferences(localStorage.getItem("credit-intel-preferences"));
  } catch {
    return { ...DEFAULT_PREFERENCES };
  }
}

export default function App() {
  const [workspace, setWorkspace] = useState<WorkspaceKey>(() => parseWorkspace(window.location.hash));
  const [preferences, setPreferences] = useState<AppPreferences>(loadPreferences);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [config, setConfig] = useState<RuntimeConfig | null>(null);
  const [catalog, setCatalog] = useState<CatalogResponse | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioSummary[]>([]);
  const [assessments, setAssessments] = useState<AssessmentRecord[]>([]);
  const [bootError, setBootError] = useState<string | null>(null);

  useEffect(() => {
    const onHashChange = () => setWorkspace(parseWorkspace(window.location.hash));
    window.addEventListener("hashchange", onHashChange);
    if (!window.location.hash) window.history.replaceState(null, "", "#/discover");
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  useEffect(() => {
    let active = true;
    async function load() {
      const results = await Promise.allSettled([
        api.health(),
        api.config(),
        api.scenarios(),
        api.catalog(),
      ]);
      if (!active) return;
      const [healthResult, configResult, scenariosResult, catalogResult] = results;
      if (healthResult.status === "fulfilled") setHealth(healthResult.value);
      if (configResult.status === "fulfilled") setConfig(configResult.value);
      if (scenariosResult.status === "fulfilled") setScenarios(scenariosResult.value);
      if (catalogResult.status === "fulfilled") setCatalog(catalogResult.value);
      if (healthResult.status === "rejected" || configResult.status === "rejected") {
        setBootError("The API is not reachable. Start the FastAPI backend, then reload this page.");
      } else if (catalogResult.status === "rejected") {
        setBootError("Core API data loaded, but the artifact catalog is unavailable. Some workspaces will be limited.");
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem("credit-intel-preferences", JSON.stringify(preferences));
    } catch {
      // Preferences are optional when storage is unavailable.
    }
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const resolved = preferences.theme === "system" ? (media.matches ? "dark" : "light") : preferences.theme;
    document.documentElement.dataset.theme = resolved;
    document.documentElement.dataset.motion = preferences.reducedMotion ? "reduced" : "full";
  }, [preferences]);

  const navigate = useCallback((next: WorkspaceKey) => {
    window.location.hash = `/${next}`;
    setWorkspace(next);
    window.scrollTo({ top: 0, behavior: preferences.reducedMotion ? "auto" : "smooth" });
  }, [preferences.reducedMotion]);

  const addAssessment = useCallback((record: AssessmentRecord) => {
    setAssessments((current) => [record, ...current].slice(0, 24));
  }, []);

  const removeAssessment = useCallback((id: string) => {
    setAssessments((current) => removeAssessmentById(current, id));
  }, []);

  const clearHistory = useCallback(() => {
    setAssessments(clearAssessments());
  }, []);

  const updatePreferences = useCallback((next: Partial<AppPreferences>) => {
    setPreferences((current) => mergePreferences(current, next));
  }, []);

  const advanceTheme = useCallback(() => {
    setPreferences((current) => mergePreferences(current, { theme: cycleTheme(current.theme) }));
  }, []);

  const motionDuration = preferences.reducedMotion ? 0 : 0.2;

  const page = useMemo(() => {
    switch (workspace) {
      case "discover":
        return <DiscoverPage health={health} config={config} catalog={catalog} scenarios={scenarios} onNavigate={navigate} />;
      case "assess":
        return (
          <AssessPage
            scenarios={scenarios}
            catalog={catalog}
            onAssessment={addAssessment}
            onNavigate={navigate}
          />
        );
      case "explore":
        return <ExplorePage catalog={catalog} />;
      case "experiment":
        return (
          <ExperimentPage
            catalog={catalog}
            assessments={assessments}
            onAssessment={addAssessment}
            scenarios={scenarios}
            config={config}
            onNavigate={navigate}
            onRemoveAssessment={removeAssessment}
            onClearAssessments={clearHistory}
          />
        );
      case "assistant":
        return <AssistantPage assessments={assessments} config={config} onNavigate={navigate} />;
      case "system":
        return (
          <SystemPage
            health={health}
            config={config}
            catalog={catalog}
            preferences={preferences}
            onPreferences={updatePreferences}
          />
        );
    }
  }, [workspace, health, config, catalog, scenarios, assessments, navigate, addAssessment, removeAssessment, clearHistory, preferences, updatePreferences]);

  return (
    <Layout
      workspace={workspace}
      onNavigate={navigate}
      health={health}
      config={config}
      preferences={preferences}
      onCycleTheme={advanceTheme}
      assessmentsCount={assessments.length}
    >
      {bootError && (
        <div className="mb-6 flex items-start gap-3 border border-[var(--negative)] bg-[var(--accent-soft)] p-4 text-sm">
          <AlertCircle className="mt-0.5 size-4 shrink-0 text-[var(--negative)]" />
          <span>{bootError}</span>
        </div>
      )}
      <AnimatePresence mode="wait">
        <motion.div
          key={workspace}
          initial={{ opacity: 0, y: preferences.reducedMotion ? 0 : 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: preferences.reducedMotion ? 0 : -6 }}
          transition={{ duration: motionDuration }}
        >
          <Suspense
            fallback={
              <div className="panel grid min-h-[320px] place-items-center p-8 text-sm text-[var(--muted)]">
                Loading workspace…
              </div>
            }
          >
            {page}
          </Suspense>
        </motion.div>
      </AnimatePresence>
    </Layout>
  );
}
