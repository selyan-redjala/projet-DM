import type { ExplanationResult, ExplanationSnapshot, ExplanationStage, EvaluationResult } from "./types";

const STAGE_KEYS = [
  "status",
  "default_probability",
  "threshold",
  "risk_label",
  "predicted_class",
  "has_history",
] as const;

function restrictedStage(value: Record<string, unknown> | undefined): ExplanationStage {
  const stage: Record<string, unknown> = {};
  if (!value) return stage;
  for (const key of STAGE_KEYS) {
    if (value[key] !== undefined) stage[key] = value[key];
  }
  return stage as ExplanationStage;
}

/** Build the only snapshot shape the explanation endpoint accepts. */
export function buildExplanationSnapshot(result: EvaluationResult): ExplanationSnapshot {
  const policy = (result?.business_recommendation ?? {}) as unknown as Record<string, unknown>;
  const recommendation =
    typeof policy.recommendation === "string" ? policy.recommendation : "manual_review";
  const business_recommendation: ExplanationSnapshot["business_recommendation"] = {
    recommendation,
  };
  if (typeof policy.reason === "string") business_recommendation.reason = policy.reason;
  if (typeof policy.educational_only === "boolean") {
    business_recommendation.educational_only = policy.educational_only;
  }

  return {
    applicant_id: result.applicant_id ?? null,
    application_validation: restrictedStage(
      result.application_validation as unknown as Record<string, unknown>,
    ),
    profile_assessment: restrictedStage(
      result.profile_assessment as unknown as Record<string, unknown>,
    ),
    transaction_assessment: restrictedStage(
      result.transaction_assessment as unknown as Record<string, unknown>,
    ),
    final_decision: restrictedStage(
      result.final_decision as unknown as Record<string, unknown>,
    ),
    business_recommendation,
  };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

function requiredString(value: Record<string, unknown>, key: string): string {
  const field = value[key];
  if (typeof field !== "string" || field.trim() === "") {
    throw new Error(`Explanation response is missing a usable ${key}.`);
  }
  return field;
}

/**
 * Reject sparse or malformed HTTP 200 responses before the UI can render them
 * as a successful explanation. TypeScript casts alone do not validate JSON.
 */
export function assertExplanationResult(value: unknown): ExplanationResult {
  if (!isRecord(value)) {
    throw new Error("Explanation response was not an object.");
  }
  requiredString(value, "status");
  const source = requiredString(value, "source");
  requiredString(value, "summary");
  requiredString(value, "recommendation");
  if (!["language_model", "deterministic_fallback"].includes(source)) {
    throw new Error("Explanation response used an unknown source.");
  }
  for (const key of ["observations", "caveats"]) {
    const list = value[key];
    if (!Array.isArray(list) || list.some((item) => typeof item !== "string")) {
      throw new Error(`Explanation response has an invalid ${key} list.`);
    }
  }
  return value as unknown as ExplanationResult;
}
