import { describe, expect, it } from "vitest";
import { compactAssessmentLabel, deriveAssessmentLabel } from "./labels";

describe("assessment labels", () => {
  it("collapses repeated provenance segments", () => {
    expect(compactAssessmentLabel("Modified CNT_CHILDREN from Modified CNT_CHILDREN from Scenario history-100100")).toBe(
      "Modified CNT_CHILDREN from Scenario history-100100",
    );
  });

  it("keeps distinct provenance segments", () => {
    expect(compactAssessmentLabel("Modified CNT_CHILDREN from Modified AMT_CREDIT from Scenario history-100100")).toBe(
      "Modified CNT_CHILDREN from Modified AMT_CREDIT from Scenario history-100100",
    );
  });

  it("derives a new label without duplicating the prefix", () => {
    expect(deriveAssessmentLabel("Modified CNT_CHILDREN", "Modified CNT_CHILDREN from Scenario history-100100")).toBe(
      "Modified CNT_CHILDREN from Scenario history-100100",
    );
  });
});
