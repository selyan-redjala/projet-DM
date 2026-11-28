import { afterEach, describe, expect, it, vi } from "vitest";
import { api, assertNoTarget } from "./api";

afterEach(() => {
  vi.unstubAllGlobals();
});

function jsonResponse(payload: unknown, ok = true): Response {
  return {
    ok,
    status: ok ? 200 : 400,
    json: async () => payload,
  } as Response;
}

describe("api client", () => {
  it("lists demo scenarios through /api/scenarios", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse([{ id: "history-100021" }]));
    vi.stubGlobal("fetch", fetchMock);

    const scenarios = await api.scenarios();

    expect(fetchMock).toHaveBeenCalledWith("/api/scenarios", expect.objectContaining({}));
    expect(scenarios[0].id).toBe("history-100021");
  });

  it("evaluates a scenario with POST and no request body", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ evaluation_status: "completed" }));
    vi.stubGlobal("fetch", fetchMock);

    await api.evaluateScenario("no-history-100007");

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/scenarios/no-history-100007/evaluate",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("surfaces backend error messages", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ message: "TARGET is not accepted." }, false)),
    );

    await expect(api.evaluatePayload({ applicant_data: {} })).rejects.toThrow(
      "TARGET is not accepted.",
    );
  });

  it("reads catalog, diagnostics and documentation through the additive endpoints", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ documents: [] }));
    vi.stubGlobal("fetch", fetchMock);

    await api.catalog();
    await api.diagnostics(false, true);
    await api.docs();
    await api.document("api");

    expect(fetchMock.mock.calls.map((call) => call[0])).toEqual([
      "/api/catalog",
      "/api/diagnostics?refresh=false&probe_llm=true",
      "/api/docs",
      "/api/docs/api",
    ]);
  });

  it("posts synthetic and preview requests as JSON without a training label", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: "ok" }));
    vi.stubGlobal("fetch", fetchMock);

    await api.syntheticProfile({ seed: 7, risk_bias: 0.2 });
    await api.syntheticHistory({ seed: 7, months: 4, risk_bias: 0.1 });
    await api.previewProfile({ AMT_CREDIT: 1000 });
    await api.previewTransaction([{ AMT_BALANCE: 10 }]);

    expect(fetchMock.mock.calls.map((call) => call[0])).toEqual([
      "/api/synthetic/profile",
      "/api/synthetic/history",
      "/api/preview/profile",
      "/api/preview/transaction",
    ]);
    for (const call of fetchMock.mock.calls) {
      expect(call[1]).toEqual(expect.objectContaining({ method: "POST" }));
      expect(JSON.stringify(call[1]?.body)).not.toContain("TARGET");
    }
  });

  it("sends only restricted frozen outputs in an explanation request", async () => {
    const explanation = {
      status: "disabled",
      source: "deterministic_fallback",
      summary: "Explanation was disabled by the request.",
      observations: ["Profile Agent produced a probability."],
      caveats: ["Educational use only."],
      recommendation: "approve",
    };
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(explanation));
    vi.stubGlobal("fetch", fetchMock);
    const snapshot = {
      applicant_id: 100021,
      evaluation_status: "completed",
      application_validation: {
        status: "valid",
        validated_profile_features: { AMT_INCOME_TOTAL: 121500, CODE_GENDER: "M" },
      },
      profile_assessment: { status: "predicted", default_probability: 0.18, threshold: 0.12 },
      transaction_assessment: { status: "no_history", has_history: false },
      final_decision: { status: "predicted", default_probability: 0.05, threshold: 0.126 },
      business_recommendation: {
        recommendation: "approve",
        reason: "educational rule",
        educational_only: true,
      },
      explanation: { status: "not_configured" },
      statuses: { profile_agent: "predicted" },
      warnings: [],
    };

    const result = await api.explainSnapshot(snapshot as never, "Why?", false);

    expect(result.status).toBe("disabled");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/assistant/explain",
      expect.objectContaining({ method: "POST" }),
    );
    const body = String(fetchMock.mock.calls[0][1]?.body);
    const payload = JSON.parse(body);
    expect(Object.keys(payload.snapshot).sort()).toEqual([
      "applicant_id",
      "application_validation",
      "business_recommendation",
      "final_decision",
      "profile_assessment",
      "transaction_assessment",
    ]);
    expect(body).not.toContain("AMT_INCOME_TOTAL");
    expect(body).not.toContain("121500");
    expect(body).not.toContain("CODE_GENDER");
    expect(body).not.toContain("validated_profile_features");
    expect(payload.snapshot.final_decision.default_probability).toBe(0.05);
    expect(payload.user_prompt).toBe("Why?");
    expect(payload.explanation_enabled).toBe(false);
  });

  it("rejects a malformed explanation response", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: "disabled" }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      api.explainSnapshot({ evaluation_status: "completed" } as never, "Why?", true),
    ).rejects.toThrow("missing a usable source");
  });
});

describe("assertNoTarget", () => {
  it("rejects TARGET at the top level and in nested history", () => {
    expect(() => assertNoTarget({ TARGET: 1 })).toThrow("TARGET");
    expect(() =>
      assertNoTarget({ applicant_data: {}, transaction_history: [{ TARGET: 0 }] }),
    ).toThrow("TARGET");
  });

  it("accepts ordinary application data", () => {
    expect(() =>
      assertNoTarget({ applicant_data: { AMT_CREDIT: 1000 }, transaction_history: [] }),
    ).not.toThrow();
  });
});
