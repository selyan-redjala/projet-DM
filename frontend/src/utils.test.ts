import { describe, expect, it } from "vitest";
import {
  formatNumber,
  formatPercent,
  recommendationLabel,
  recommendationTone,
  resolveGenerationSeed,
} from "./utils";

describe("formatting helpers", () => {
  it("formats probabilities and handles missing values", () => {
    expect(formatPercent(0.12614)).toBe("12.61%");
    expect(formatPercent(null)).toBe("—");
    expect(formatNumber(0.74195464, 4)).toBe("0.7420");
  });

  it("maps recommendations to labels and tones", () => {
    expect(recommendationLabel("manual_review")).toBe("Manual review");
    expect(recommendationTone("approve")).toBe("positive");
    expect(recommendationTone("reject")).toBe("negative");
    expect(recommendationTone(undefined)).toBe("warning");
  });
});

describe("generation seed resolution", () => {
  it("advances the seed on each ordinary generation", () => {
    const first = resolveGenerationSeed(42, false);
    const second = resolveGenerationSeed(first, false);

    expect([first, second]).toEqual([43, 44]);
    expect(resolveGenerationSeed(2_147_483_647, false)).toBe(0);
  });

  it("reuses a locked seed for reproducibility", () => {
    const seeds = [42, 42, 42].map((seed) => resolveGenerationSeed(seed, true));

    expect(seeds).toEqual([42, 42, 42]);
  });
});
