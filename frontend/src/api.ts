import type {
  EvaluationResult,
  HealthResponse,
  MetricsResponse,
  RuntimeConfig,
  ScenarioDetail,
  ScenarioSummary,
} from "./types";

const RAW_BASE = import.meta.env.VITE_API_BASE_URL || "/api";
const API_BASE = RAW_BASE.replace(/\/$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!response.ok) {
    let message = `Request failed with ${response.status}`;
    try {
      const body = (await response.json()) as { message?: string; detail?: string };
      message = body.message ?? body.detail ?? message;
    } catch {
      // Keep the HTTP status message when the body is not JSON.
    }
    throw new Error(message);
  }
  return (await response.json()) as T;
}

/** Reject the training label anywhere in a user-supplied payload. */
export function assertNoTarget(value: unknown, path = "payload"): void {
  if (Array.isArray(value)) {
    value.forEach((item, index) => assertNoTarget(item, `${path}[${index}]`));
    return;
  }
  if (value && typeof value === "object") {
    for (const [key, child] of Object.entries(value as Record<string, unknown>)) {
      if (key === "TARGET") {
        throw new Error(`${path}.TARGET is a training label and cannot be submitted.`);
      }
      assertNoTarget(child, `${path}.${key}`);
    }
  }
}

export const api = {
  health: () => request<HealthResponse>("/health"),
  scenarios: () => request<ScenarioSummary[]>("/scenarios"),
  scenario: (id: string) => request<ScenarioDetail>(`/scenarios/${encodeURIComponent(id)}`),
  metrics: () => request<MetricsResponse>("/metrics"),
  config: () => request<RuntimeConfig>("/config"),
  evaluateScenario: (id: string) =>
    request<EvaluationResult>(`/scenarios/${encodeURIComponent(id)}/evaluate`, {
      method: "POST",
    }),
  evaluatePayload: (payload: Record<string, unknown>) => {
    assertNoTarget(payload);
    return request<EvaluationResult>("/evaluate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};
