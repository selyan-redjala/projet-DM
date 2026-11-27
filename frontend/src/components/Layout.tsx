import type { ReactNode } from "react";
import { Activity, BrainCircuit, Gauge, Info, ShieldCheck } from "lucide-react";
import type { HealthResponse, RuntimeConfig } from "../types";

export type PageKey = "home" | "evaluate" | "models" | "about";

interface NavItem {
  key: PageKey;
  label: string;
  icon: typeof Activity;
}

const NAV_ITEMS: NavItem[] = [
  { key: "home", label: "Overview", icon: Gauge },
  { key: "evaluate", label: "Assessment", icon: Activity },
  { key: "models", label: "Model intelligence", icon: BrainCircuit },
  { key: "about", label: "Architecture", icon: Info },
];

interface LayoutProps {
  page: PageKey;
  onNavigate: (page: PageKey) => void;
  health: HealthResponse | null;
  config: RuntimeConfig | null;
  children: ReactNode;
}

export default function Layout({
  page,
  onNavigate,
  health,
  config,
  children,
}: LayoutProps) {
  const current = NAV_ITEMS.find((item) => item.key === page) ?? NAV_ITEMS[0];
  const modelsReady = health
    ? Object.values(health.models).filter(Boolean).length
    : 0;

  return (
    <div className="min-h-screen lg:flex">
      <aside className="border-b border-white/10 bg-[#080d18]/90 backdrop-blur-xl lg:fixed lg:inset-y-0 lg:w-72 lg:border-b-0 lg:border-r">
        <div className="flex items-center gap-3 px-6 py-6">
          <div className="grid size-11 place-items-center rounded-2xl bg-gradient-to-br from-teal-300/25 to-sky-400/15 ring-1 ring-teal-200/25">
            <ShieldCheck className="size-5 text-teal-200" />
          </div>
          <div>
            <p className="text-sm font-semibold tracking-wide text-white">Solvency Studio</p>
            <p className="text-[11px] uppercase tracking-[0.2em] text-slate-500">
              Multi-agent credit risk
            </p>
          </div>
        </div>

        <nav className="flex gap-1 overflow-x-auto px-4 pb-4 lg:flex-col lg:px-3">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = item.key === page;
            return (
              <button
                key={item.key}
                type="button"
                onClick={() => onNavigate(item.key)}
                className={`flex shrink-0 items-center gap-3 rounded-xl px-4 py-3 text-left text-sm transition ${
                  active
                    ? "bg-white/10 text-white ring-1 ring-white/10"
                    : "text-slate-400 hover:bg-white/5 hover:text-slate-200"
                }`}
              >
                <Icon className={`size-4 ${active ? "text-teal-200" : ""}`} />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="hidden px-6 py-5 lg:block">
          <div className="panel-soft rounded-2xl p-4">
            <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Runtime</p>
            <div className="mt-3 flex items-center gap-2">
              <span className="relative flex size-2">
                <span className="absolute inline-flex size-full animate-ping rounded-full bg-teal-300 opacity-60" />
                <span className="relative inline-flex size-2 rounded-full bg-teal-300" />
              </span>
              <span className="text-sm text-slate-200">
                {health ? `${modelsReady}/3 models online` : "Checking services…"}
              </span>
            </div>
            <p className="mt-3 text-xs leading-relaxed text-slate-500">
              Explanations: {config?.explanation.configured ? config.explanation.model : "offline fallback"}
            </p>
          </div>
        </div>
      </aside>

      <div className="min-w-0 flex-1 lg:ml-72">
        <header className="border-b border-white/10 px-5 py-6 sm:px-8 lg:px-10">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-[11px] uppercase tracking-[0.22em] text-teal-200/70">
                Credit intelligence workspace
              </p>
              <h1 className="mt-1 text-2xl font-semibold text-white sm:text-3xl">
                {current.label}
              </h1>
            </div>
            <div className="flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 py-2 text-xs text-slate-300">
              <span className={`size-2 rounded-full ${health?.status === "ok" ? "bg-emerald-300" : "bg-amber-300"}`} />
              {health?.status === "ok" ? "API connected" : "Connecting"}
              {config?.api.version ? ` · v${config.api.version}` : ""}
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-[1400px] px-5 py-8 sm:px-8 lg:px-10">
          {children}
        </main>

        <footer className="mx-auto max-w-[1400px] px-5 pb-10 text-xs leading-relaxed text-slate-600 sm:px-8 lg:px-10">
          Educational research platform. Model outputs and policy recommendations are not lending decisions and do not disclose training labels.
        </footer>
      </div>
    </div>
  );
}
