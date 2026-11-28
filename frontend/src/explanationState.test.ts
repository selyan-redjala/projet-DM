import { describe, expect, it } from "vitest";
import { explanationReducer, initialExplanationState } from "./explanationState";

const result = {
  status: "not_configured",
  source: "deterministic_fallback",
  summary: "Frozen summary.",
  observations: ["one"],
  caveats: ["two"],
  recommendation: "approve",
};

describe("explanation request state", () => {
  it("clears loading, error and explanation state when the snapshot changes mid-flight", () => {
    const started = explanationReducer(
      { ...initialExplanationState(), selectedId: "a", error: "old error" },
      { type: "start", generation: 1 },
    );
    expect(started.running).toBe(true);

    const switched = explanationReducer(started, { type: "select", id: "b" });

    expect(switched.running).toBe(false);
    expect(switched.error).toBeNull();
    expect(switched.explanation).toBeNull();
    expect(switched.generation).toBe(2);
  });

  it("ignores a stale response so it cannot overwrite the new snapshot", () => {
    const started = explanationReducer(
      { ...initialExplanationState(), selectedId: "a" },
      { type: "start", generation: 1 },
    );
    const switched = explanationReducer(started, { type: "select", id: "b" });
    const stale = explanationReducer(switched, { type: "result", generation: 1, result });

    expect(stale).toBe(switched);
    expect(stale.explanation).toBeNull();
    expect(stale.running).toBe(false);
  });

  it("applies only the current generation and clears the previous error", () => {
    const failed = explanationReducer(
      { ...initialExplanationState(), selectedId: "b" },
      { type: "failure", generation: 2, error: "network down" },
    );
    const restarted = explanationReducer(failed, { type: "start", generation: 3 });
    const settled = explanationReducer(restarted, { type: "result", generation: 3, result });

    expect(settled.error).toBeNull();
    expect(settled.explanation?.recommendation).toBe("approve");
    expect(settled.running).toBe(false);
  });
});
