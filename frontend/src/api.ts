import type {
  CatalogResponse,
  DiagnosticsResponse,
  DocumentDetail,
  DocumentSummary,
  EvaluationPayload,
  EvaluationResult,
  HealthResponse,
  MetricsResponse,
  PreviewProfileResponse,
  PreviewTransactionResponse,
  RuntimeConfig,
  ScenarioDetail,
  ScenarioSummary,
  SyntheticHistoryResponse,
  SyntheticProfileResponse,
} from "./types";
import { assertExplanationResult, buildExplanationSnapshot } from "./explanationContract";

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
  catalog: () => request<CatalogResponse>("/catalog"),
  docs: () => request<{ documents: DocumentSummary[] }>("/docs"),
  document: (id: string) =>
    request<DocumentDetail>(`/docs/${encodeURIComponent(id)}`),
  diagnostics: (refresh = false, probeLlm = false) =>
    request<DiagnosticsResponse>(
      `/diagnostics?refresh=${refresh ? "true" : "false"}&probe_llm=${probeLlm ? "true" : "false"}`,
    ),
  syntheticProfile: (params: { seed: number; risk_bias: number; applicant_id?: number | null }) => {
    assertNoTarget(params);
    return request<SyntheticProfileResponse>("/synthetic/profile", {
      method: "POST",
      body: JSON.stringify(params),
    });
  },
  syntheticHistory: (params: {
    seed: number;
    months: number;
    risk_bias: number;
    applicant_id?: number | null;
  }) => {
    assertNoTarget(params);
    return request<SyntheticHistoryResponse>("/synthetic/history", {
      method: "POST",
      body: JSON.stringify(params),
    });
  },
  previewProfile: (application: Record<string, unknown>) => {
    assertNoTarget(application);
    return request<PreviewProfileResponse>("/preview/profile", {
      method: "POST",
      body: JSON.stringify({ application }),
    });
  },
  previewTransaction: (history: Array<Record<string, unknown>>) => {
    assertNoTarget(history);
    return request<PreviewTransactionResponse>("/preview/transaction", {
      method: "POST",
      body: JSON.stringify({ history }),
    });
  },
  evaluateScenario: (id: string) =>
    request<EvaluationResult>(`/scenarios/${encodeURIComponent(id)}/evaluate`, {
      method: "POST",
    }),
  evaluatePayload: (payload: EvaluationPayload | Record<string, unknown>) => {
    assertNoTarget(payload);
    return request<EvaluationResult>("/evaluate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  explainSnapshot: async (
    snapshot: EvaluationResult,
    userPrompt: string | null,
    enabled: boolean,
  ) => {
    assertNoTarget(snapshot);
    // Only frozen stage outputs cross the network. Applicant feature values,
    // validation payloads, training labels and raw artifacts stay in the browser.
    const context = buildExplanationSnapshot(snapshot);
    const payload = await request<unknown>("/assistant/explain", {
      method: "POST",
      body: JSON.stringify({
        snapshot: context,
        user_prompt: userPrompt,
        explanation_enabled: enabled,
      }),
    });
    return assertExplanationResult(payload);
  },
};
