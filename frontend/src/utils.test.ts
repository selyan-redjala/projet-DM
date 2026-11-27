import { describe, expect, it } from "vitest";
import {
  formatNumber,
  formatPercent,
  recommendationLabel,
  recommendationTone,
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
