import { describe, expect, it } from "vitest";
import { assertExplanationResult, buildExplanationSnapshot } from "./explanationContract";
import type { EvaluationResult } from "./types";

const complete = {
  status: "not_configured",
  source: "deterministic_fallback",
  summary: "A deterministic summary.",
  observations: ["Profile Agent produced a probability."],
  caveats: ["Educational use only."],
  recommendation: "approve",
};

describe("explanation response contract", () => {
  it("accepts a complete grounded explanation", () => {
    expect(assertExplanationResult(complete).recommendation).toBe("approve");
  });

  it("rejects sparse HTTP 200 payloads that would render a mismatch tag", () => {
    expect(() => assertExplanationResult({ status: "disabled" })).toThrow("missing a usable source");
    expect(() => assertExplanationResult({ ...complete, recommendation: undefined })).toThrow("recommendation");
  });

  it("rejects an unknown source", () => {
    expect(() => assertExplanationResult({ ...complete, source: "mystery" })).toThrow("unknown source");
  });
});

describe("explanation snapshot projection", () => {
  it("keeps only frozen output fields and drops applicant feature values", () => {
    const result = {
      applicant_id: 100021,
      evaluation_status: "completed",
      application_validation: {
        status: "valid",
        validated_profile_features: { AMT_INCOME_TOTAL: 121500, TARGET: 1 },
      },
      profile_assessment: { status: "predicted", default_probability: 0.18, threshold: 0.12 },
      transaction_assessment: { status: "no_history", has_history: false },
      final_decision: {
        status: "predicted",
        default_probability: 0.19,
        threshold: 0.126,
        predicted_class: 0,
      },
      business_recommendation: {
        recommendation: "approve",
        reason: "educational rule",
        educational_only: true,
        thresholds: { decision_threshold: 0.126 },
      },
      explanation: { status: "not_configured" },
      statuses: { profile_agent: "predicted" },
      warnings: [],
    } as unknown as EvaluationResult;

    const context = buildExplanationSnapshot(result);
    const serialized = JSON.stringify(context);

    expect(Object.keys(context).sort()).toEqual([
      "applicant_id",
      "application_validation",
      "business_recommendation",
      "final_decision",
      "profile_assessment",
      "transaction_assessment",
    ]);
    expect(serialized).not.toContain("AMT_INCOME_TOTAL");
    expect(serialized).not.toContain("121500");
    expect(serialized).not.toContain("TARGET");
    expect(serialized).not.toContain("validated_profile_features");
    expect(context.final_decision.default_probability).toBe(0.19);
    expect(context.business_recommendation.recommendation).toBe("approve");
  });
});
