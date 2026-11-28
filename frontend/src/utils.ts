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
    return "border-[var(--positive)] text-[var(--positive)]";
  }
  if (tone === "negative") {
    return "border-[var(--negative)] text-[var(--negative)]";
  }
  return "border-[var(--warning)] text-[var(--warning)]";
}

const MAX_GENERATION_SEED = 2_147_483_647;

/**
 * Resolve the seed for one generation request.
 *
 * Ordinary generation advances the seed so each click produces a different
 * applicant. A locked seed is reused exactly, preserving reproducibility.
 */
export function resolveGenerationSeed(currentSeed: number, locked: boolean): number {
  if (locked) return currentSeed;
  return currentSeed >= MAX_GENERATION_SEED ? 0 : currentSeed + 1;
}
