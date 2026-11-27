export function formatPercent(value: number | null | undefined, digits = 2): string {
  if (typeof value !== "number" || !Number.isFinite(value)) return "—";
  return `${(value * 100).toFixed(digits)}%`;
}

export function formatNumber(value: number | null | undefined, digits = 4): string {
  if (typeof value !== "number" || !Number.isFinite(value)) return "—";
  return value.toFixed(digits);
}

export type RecommendationTone = "positive" | "negative" | "warning";

export function recommendationTone(
  recommendation: string | undefined,
): RecommendationTone {
  if (recommendation === "approve") return "positive";
  if (recommendation === "reject") return "negative";
  return "warning";
}

export function recommendationLabel(recommendation: string | undefined): string {
  if (recommendation === "approve") return "Approve";
  if (recommendation === "reject") return "Reject";
  if (recommendation === "manual_review") return "Manual review";
  return "Unavailable";
}

export function toneClasses(tone: RecommendationTone): string {
  if (tone === "positive") {
    return "border-teal-300/30 bg-teal-300/10 text-teal-200";
  }
  if (tone === "negative") {
    return "border-rose-300/30 bg-rose-300/10 text-rose-200";
  }
  return "border-amber-300/30 bg-amber-300/10 text-amber-100";
}
