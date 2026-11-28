import type { AppPreferences } from "./types";

export const DEFAULT_PREFERENCES: AppPreferences = {
  theme: "dark",
  compact: false,
  reducedMotion: false,
  showTechnicalIds: false,
};

const THEMES: AppPreferences["theme"][] = ["dark", "light", "system"];

function booleanOrDefault(value: unknown, fallback: boolean): boolean {
  return typeof value === "boolean" ? value : fallback;
}

/** Hydrate preferences without allowing a corrupt stored value to break the UI. */
export function parsePreferences(raw: string | null): AppPreferences {
  if (!raw) return { ...DEFAULT_PREFERENCES };
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      return { ...DEFAULT_PREFERENCES };
    }
    const value = parsed as Partial<AppPreferences>;
    return {
      theme: THEMES.includes(value.theme as AppPreferences["theme"])
        ? (value.theme as AppPreferences["theme"])
        : DEFAULT_PREFERENCES.theme,
      compact: booleanOrDefault(value.compact, DEFAULT_PREFERENCES.compact),
      reducedMotion: booleanOrDefault(value.reducedMotion, DEFAULT_PREFERENCES.reducedMotion),
      showTechnicalIds: booleanOrDefault(value.showTechnicalIds, DEFAULT_PREFERENCES.showTechnicalIds),
    };
  } catch {
    return { ...DEFAULT_PREFERENCES };
  }
}

export function mergePreferences(
  current: AppPreferences,
  next: Partial<AppPreferences>,
): AppPreferences {
  return { ...current, ...next };
}

export function cycleTheme(theme: AppPreferences["theme"]): AppPreferences["theme"] {
  const index = THEMES.indexOf(theme);
  return THEMES[(index + 1) % THEMES.length];
}

/** Root class used by CSS to reduce panel padding and vertical rhythm. */
export function densityClass(compact: boolean): string {
  return compact ? "compact-density" : "";
}
