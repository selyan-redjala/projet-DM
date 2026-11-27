import { lazy, Suspense, useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { AlertCircle } from "lucide-react";
import { api } from "./api";
import Layout, { type PageKey } from "./components/Layout";

const AboutPage = lazy(() => import("./pages/AboutPage"));
const EvaluatePage = lazy(() => import("./pages/EvaluatePage"));
const HomePage = lazy(() => import("./pages/HomePage"));
const ModelsPage = lazy(() => import("./pages/ModelsPage"));
import type { HealthResponse, MetricsResponse, RuntimeConfig, ScenarioSummary } from "./types";

export default function App() {
  const [page, setPage] = useState<PageKey>("home");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [config, setConfig] = useState<RuntimeConfig | null>(null);
  const [metrics, setMetrics] = useState<MetricsResponse | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioSummary[]>([]);
  const [bootError, setBootError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      const [healthResult, configResult, metricsResult, scenariosResult] =
        await Promise.allSettled([
          api.health(),
          api.config(),
          api.metrics(),
          api.scenarios(),
        ]);
      if (!active) return;
      if (healthResult.status === "fulfilled") setHealth(healthResult.value);
      if (configResult.status === "fulfilled") setConfig(configResult.value);
      if (metricsResult.status === "fulfilled") setMetrics(metricsResult.value);
      if (scenariosResult.status === "fulfilled") setScenarios(scenariosResult.value);
      const failures = [
        healthResult,
        configResult,
        metricsResult,
        scenariosResult,
      ].filter((result) => result.status === "rejected");
      if (failures.length > 0) {
        setBootError("Some API data could not be loaded. Start the FastAPI backend on port 8000.");
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  function navigate(next: PageKey) {
    setPage(next);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  return (
    <Layout page={page} onNavigate={navigate} health={health} config={config}>
      {bootError && (
        <div className="mb-6 flex items-start gap-3 rounded-2xl border border-amber-300/25 bg-amber-300/10 p-4 text-sm text-amber-100">
          <AlertCircle className="mt-0.5 size-4 shrink-0" />
          {bootError}
        </div>
      )}
      <AnimatePresence mode="wait">
        <motion.div
          key={page}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={{ duration: 0.22 }}
        >
          <Suspense
            fallback={
              <div className="panel grid min-h-[300px] place-items-center rounded-3xl text-sm text-slate-500">
                Loading workspace…
              </div>
            }
          >
            {page === "home" && (
              <HomePage
                health={health}
                metrics={metrics}
                scenarios={scenarios}
                onNavigate={navigate}
              />
            )}
            {page === "evaluate" && <EvaluatePage scenarios={scenarios} />}
            {page === "models" && <ModelsPage metrics={metrics} config={config} />}
            {page === "about" && <AboutPage />}
          </Suspense>
        </motion.div>
      </AnimatePresence>
    </Layout>
  );
}
