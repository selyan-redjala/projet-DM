import { describe, expect, it } from "vitest";
import { cycleTheme, DEFAULT_PREFERENCES, densityClass, mergePreferences, parsePreferences } from "./preferences";

describe("preference persistence helpers", () => {
  it("falls back to defaults for corrupt stored values", () => {
    expect(parsePreferences(null)).toEqual(DEFAULT_PREFERENCES);
    expect(parsePreferences("not json")).toEqual(DEFAULT_PREFERENCES);
    expect(parsePreferences('{"theme":"neon","compact":"yes"}')).toEqual(DEFAULT_PREFERENCES);
  });

  it("preserves valid stored values and ignores unknown keys", () => {
    expect(parsePreferences('{"theme":"system","compact":true,"showTechnicalIds":true,"unknown":1}')).toEqual({
      theme: "system",
      compact: true,
      reducedMotion: false,
      showTechnicalIds: true,
    });
  });

  it("cycles themes in the documented order", () => {
    expect(cycleTheme("dark")).toBe("light");
    expect(cycleTheme("light")).toBe("system");
    expect(cycleTheme("system")).toBe("dark");
    expect(mergePreferences(DEFAULT_PREFERENCES, { compact: true }).compact).toBe(true);
  });

  it("maps compact preference to a density class", () => {
    expect(densityClass(false)).toBe("");
    expect(densityClass(true)).toBe("compact-density");
  });
});
