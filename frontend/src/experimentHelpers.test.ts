import { describe, expect, it } from "vitest";
import {
  applyHistoryOperation,
  clearAssessments,
  formatProbabilityPointDelta,
  hasUsableHistory,
  hypotheticalPolicy,
  normalizeHistory,
  probabilityClass,
  removeAssessmentById,
  savedThreshold,
  sensitivityData,
  thresholdChartDomain,
} from "./experimentHelpers";
import type { AssessmentRecord, JsonRecord } from "./types";

describe("threshold playground helpers", () => {
  it("loads and clamps the saved operating point", () => {
    expect(savedThreshold(0.6220235228538513)).toBe(0.6220235228538513);
    expect(savedThreshold("not a number")).toBe(0.5);
    expect(savedThreshold(4)).toBe(1);
  });

  it("maps a saved probability to a class and applies the educational margins", () => {
    expect(probabilityClass(0.126, 0.126)).toBe(1);
    expect(probabilityClass(0.1259, 0.126)).toBe(0);
    expect(probabilityClass(null, 0.126)).toBeNull();
    expect(hypotheticalPolicy(0.1, 0.126, 0.02, 0.05)).toBe("approve");
    expect(hypotheticalPolicy(0.18, 0.126, 0.02, 0.05)).toBe("reject");
    expect(hypotheticalPolicy(0.14, 0.126, 0.02, 0.05)).toBe("manual_review");
    expect(hypotheticalPolicy(null, 0.126, 0.02, 0.05)).toBe("manual_review");
  });

  it("builds a deterministic step curve and a meaningful chart domain", () => {
    const points = sensitivityData(0.25);
    expect(points).toHaveLength(101);
    expect(points[25].predictedClass).toBe(1);
    expect(points[26].predictedClass).toBe(0);
    expect(thresholdChartDomain("full", 0.25)).toEqual([0, 1]);
    expect(thresholdChartDomain("detail", 0.25)).toEqual([0.15, 0.35]);
  });

  it("clamps the detail domain at both edges and keeps full range restore", () => {
    expect(thresholdChartDomain("detail", 0)).toEqual([0, 0.1]);
    expect(thresholdChartDomain("detail", 1)).toEqual([0.9, 1]);
    expect(thresholdChartDomain("detail", null)).toEqual([0, 1]);
    expect(thresholdChartDomain("full", 0.99)).toEqual([0, 1]);
  });
});

describe("experiment history helpers", () => {
  const history: JsonRecord[] = [
    { MONTHS_BALANCE: -1, SK_DPD: 0, SK_DPD_DEF: 0 },
    { MONTHS_BALANCE: -2, SK_DPD: 3, SK_DPD_DEF: 3 },
  ];

  it("normalizes empty arrays so both contrast branches differ", () => {
    expect(normalizeHistory([])).toBeNull();
    expect(hasUsableHistory([])).toBe(false);
    expect(hasUsableHistory(history)).toBe(true);
    expect(normalizeHistory(history)).not.toBe(history);
  });

  it("applies each history operation without mutating the source", () => {
    expect(applyHistoryOperation("remove_all", history, 0)).toBeNull();
    expect(applyHistoryOperation("drop_last", history, 0)).toHaveLength(1);
    const appended = applyHistoryOperation("append_copy", history, 0);
    const updatedDpd = applyHistoryOperation("set_dpd", history, 7);
    expect(appended?.[0]?.MONTHS_BALANCE).toBe(-2);
    expect(updatedDpd?.[1]?.SK_DPD).toBe(7);
    expect(history[1].SK_DPD).toBe(3);
  });

  it("deletes one record or the whole session history", () => {
    const records = [
      { id: "a", label: "A" },
      { id: "b", label: "B" },
    ] as AssessmentRecord[];
    expect(removeAssessmentById(records, "a").map((item) => item.id)).toEqual(["b"]);
    expect(clearAssessments()).toEqual([]);
  });
});

describe("comparison units", () => {
  it("reports probability differences in percentage points", () => {
    expect(formatProbabilityPointDelta(0.5, 0.5073)).toBe("-0.73 pp");
    expect(formatProbabilityPointDelta(0.5073, 0.5)).toBe("+0.73 pp");
    expect(formatProbabilityPointDelta(null, 0.5)).toBe("—");
  });
});
