import type { AssessmentRecord, JsonRecord } from "./types";

export type ChartScale = "full" | "detail";
export type HistoryOperation = "none" | "drop_last" | "append_copy" | "set_dpd" | "remove_all";
export type Recommendation = "approve" | "reject" | "manual_review";

function finite(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

export function clamp01(value: number): number {
  return Math.min(1, Math.max(0, value));
}

export function savedThreshold(value: unknown): number {
  const parsed = finite(value);
  return parsed === null ? 0.5 : clamp01(parsed);
}

export function probabilityClass(
  probability: number | null,
  threshold: number,
): 0 | 1 | null {
  if (probability === null) return null;
  return probability >= threshold ? 1 : 0;
}

/** Mirror the documented educational policy for a hypothetical threshold only. */
export function hypotheticalPolicy(
  probability: number | null,
  threshold: number,
  approveMargin: number,
  rejectMargin: number,
): Recommendation {
  if (probability === null) return "manual_review";
  const approveBoundary = threshold - approveMargin;
  const rejectBoundary = threshold + rejectMargin;
  if (probability <= approveBoundary) return "approve";
  if (probability >= rejectBoundary) return "reject";
  return "manual_review";
}

export function sensitivityData(probability: number | null, points = 101) {
  if (probability === null) return [];
  return Array.from({ length: points }, (_, index) => {
    const value = index / (points - 1);
    return { threshold: value, predictedClass: probability >= value ? 1 : 0 };
  });
}

export function thresholdChartDomain(
  scale: ChartScale,
  probability: number | null,
): [number, number] {
  if (scale === "full" || probability === null) return [0, 1];
  const lower = Number(clamp01(probability - 0.1).toFixed(12));
  const upper = Number(clamp01(probability + 0.1).toFixed(12));
  return lower === upper ? [0, 1] : [lower, upper];
}

export function normalizeHistory(
  history: JsonRecord[] | null | undefined,
): JsonRecord[] | null {
  if (!Array.isArray(history) || history.length === 0) return null;
  return history.map((row) => ({ ...row }));
}

export function hasUsableHistory(
  history: JsonRecord[] | null | undefined,
): boolean {
  return normalizeHistory(history) !== null;
}

export function applyHistoryOperation(
  operation: HistoryOperation,
  history: JsonRecord[] | null | undefined,
  dpdValue: number,
): JsonRecord[] | null {
  if (operation === "remove_all") return null;
  const rows = normalizeHistory(history) ?? [];
  if (operation === "drop_last") return rows.length > 0 ? rows.slice(0, -1) : null;
  if (operation === "append_copy") {
    if (rows.length === 0) return null;
    const oldest = rows[0];
    const month = finite(oldest.MONTHS_BALANCE);
    return [
      { ...oldest, MONTHS_BALANCE: month === null ? -rows.length - 1 : month - 1 },
      ...rows,
    ];
  }
  if (operation === "set_dpd") {
    return rows.map((row) => ({ ...row, SK_DPD: dpdValue, SK_DPD_DEF: dpdValue }));
  }
  return rows.length > 0 ? rows : null;
}

/** Probability differences are percentage points, not percent changes. */
export function formatProbabilityPointDelta(
  right: number | null,
  left: number | null,
  digits = 2,
): string {
  if (right === null || left === null) return "—";
  const difference = (right - left) * 100;
  return `${difference > 0 ? "+" : ""}${difference.toFixed(digits)} pp`;
}

export function removeAssessmentById(
  records: AssessmentRecord[],
  id: string,
): AssessmentRecord[] {
  return records.filter((record) => record.id !== id);
}

export function clearAssessments(): AssessmentRecord[] {
  return [];
}
