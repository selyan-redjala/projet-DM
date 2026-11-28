import { useRef, type ReactNode } from "react";
import {
  Compass,
  FlaskConical,
  Microscope,
  MessagesSquare,
  ScanLine,
  SlidersHorizontal,
  Scan,
} from "lucide-react";
import { activateSkipLink } from "../a11y";
import { densityClass } from "../preferences";
import type { AppPreferences, HealthResponse, RuntimeConfig, WorkspaceKey } from "../types";

interface NavItem {
  key: WorkspaceKey;
  index: string;
  label: string;
  icon: typeof Compass;
}

const WORKSPACES: NavItem[] = [
  { key: "discover", index: "01", label: "Discover", icon: Compass },
  { key: "assess", index: "02", label: "Assess", icon: ScanLine },
  { key: "explore", index: "03", label: "Explore", icon: Microscope },
  { key: "experiment", index: "04", label: "Experiment", icon: FlaskConical },
  { key: "assistant", index: "05", label: "Intelligence Assistant", icon: MessagesSquare },
];

const SYSTEM_ITEM: NavItem = {
  key: "system",
  index: "SYS",
  label: "System & settings",
  icon: SlidersHorizontal,
};

interface LayoutProps {
  workspace: WorkspaceKey;
  onNavigate: (workspace: WorkspaceKey) => void;
  health: HealthResponse | null;
  config: RuntimeConfig | null;
  preferences: AppPreferences;
  onCycleTheme: () => void;
  assessmentsCount: number;
  children: ReactNode;
}

export default function Layout({
  workspace,
  onNavigate,
  health,
  config,
  preferences,
  onCycleTheme,
  assessmentsCount,
  children,
}: LayoutProps) {
  const current = [...WORKSPACES, SYSTEM_ITEM].find((item) => item.key === workspace) ?? WORKSPACES[0];
  const modelsReady = health ? Object.values(health.models).filter(Boolean).length : 0;
  const apiConnected = health?.status === "ok";
  const mainRef = useRef<HTMLElement | null>(null);

  function renderNavItem(item: NavItem) {
    const Icon = item.icon;
    const active = item.key === workspace;
    return (
      <button
        key={item.key}
        type="button"
        onClick={() => onNavigate(item.key)}
        aria-current={active ? "page" : undefined}
        data-active={active}
        className={`rail-link group flex w-full shrink-0 items-center gap-3 text-left transition ${
          active
            ? "bg-[var(--accent-soft)] text-[var(--ink)]"
            : "text-[var(--muted)] hover:bg-[var(--surface-2)] hover:text-[var(--ink)]"
        }`}
      >
        <span className="rail-icon">
          <Icon className={`size-4 ${active ? "text-[var(--accent)]" : ""}`} />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[0.88rem] font-semibold">{item.label}</span>
          <span className="mono block text-[0.75rem] tracking-[0.12em] text-[var(--faint)]">
            {item.index}
          </span>
        </span>
      </button>
    );
  }

  const rootClass = ["min-h-screen", densityClass(preferences.compact), preferences.compact ? "text-sm" : ""]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={rootClass}>
      <a
        href="#main-content"
        onClick={(event) => activateSkipLink(event, mainRef.current)}
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:bg-[var(--surface)] focus:px-4 focus:py-2 focus:text-[var(--ink)]"
      >
        Skip to content
      </a>

      <aside className="instrument-rail border-b border-[var(--line)] lg:fixed lg:inset-y-0 lg:left-0 lg:flex lg:w-[268px] lg:flex-col lg:border-b-0 lg:border-r">
        <div className="flex items-center justify-between gap-3 border-b border-[var(--line)] px-6 py-6">
          <div className="flex items-center gap-3">
            <div className="rail-mark" aria-hidden>
              CI
            </div>
            <div className="min-w-0">
              <p className="rail-brand truncate">Credit Intelligence</p>
              <p className="mono mt-1 text-[0.75rem] uppercase tracking-[0.16em] text-[var(--faint)]">
                Scientific platform
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onCycleTheme}
            className="btn btn-quiet hidden px-2.5 py-1.5 text-[0.78rem] lg:inline-flex"
            aria-label={`Theme: ${preferences.theme}. Click to change.`}
          >
            {preferences.theme}
          </button>
        </div>

        <nav
          aria-label="Primary workspaces"
          className="flex gap-1 overflow-x-auto px-3 py-3 lg:mt-2 lg:flex-col lg:gap-1.5 lg:overflow-visible lg:px-4"
        >
          {WORKSPACES.map(renderNavItem)}
          <div className="hidden lg:my-3 lg:block lg:border-t lg:border-[var(--line)]" />
          {renderNavItem(SYSTEM_ITEM)}
        </nav>

        <div className="hidden mt-auto border-t border-[var(--line)] px-6 py-5 lg:block">
          <p className="eyebrow">Runtime</p>
          <div className="status-pill mt-3 w-full">
            <span className="signal-dot" data-tone={apiConnected ? "positive" : "warning"} />
            <span>{apiConnected ? `API connected · ${modelsReady}/3 models` : "API not connected"}</span>
          </div>
          <p className="muted mt-3 text-[0.78rem] leading-relaxed">
            {assessmentsCount} assessment{assessmentsCount === 1 ? "" : "s"} in this session
          </p>
          <p className="faint mono mt-3 text-[0.75rem]">v{config?.api.version ?? "—"}</p>
        </div>
      </aside>

      <div className="min-w-0 lg:ml-[268px]">
        <header className="topbar sticky top-0 z-20 border-b border-[var(--line)] px-5 py-4 sm:px-8 lg:px-10">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <span className="rail-mark !size-8 !rounded-[10px] !text-[0.8rem] lg:hidden" aria-hidden>
                <Scan className="size-4" />
              </span>
              <div>
                <p className="text-[0.78rem] font-semibold tracking-[0.04em] text-[var(--accent)]">
                  {current.index} / {current.label}
                </p>
                <p className="muted mt-0.5 text-[0.78rem]">
                  Deterministic pipeline · frozen artifacts · educational outputs
                </p>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="status-pill">
                <span className="signal-dot" data-tone={apiConnected ? "positive" : "warning"} />
                {apiConnected ? "API online" : "API offline"}
              </span>
              <button type="button" onClick={onCycleTheme} className="btn lg:hidden">
                Theme: {preferences.theme}
              </button>
            </div>
          </div>
        </header>

        <main
          id="main-content"
          ref={mainRef}
          tabIndex={-1}
          className="mx-auto max-w-[1320px] px-5 py-9 sm:px-8 lg:px-10 lg:py-12"
        >
          {children}
        </main>

        <footer className="mx-auto max-w-[1320px] border-t border-[var(--line)] px-5 py-6 text-[0.78rem] leading-relaxed text-[var(--faint)] sm:px-8 lg:px-10">
          Probabilities are model outputs. Thresholds were fixed on validation data. Policy recommendations are
          configurable, educational, and never lending decisions. No training label is disclosed.
        </footer>
      </div>
    </div>
  );
}
