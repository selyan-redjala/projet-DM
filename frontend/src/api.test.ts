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
