export type JsonRecord = Record<string, unknown>;

export interface HealthResponse {
  status: string;
  api_title: string;
  models: Record<string, boolean>;
  explanation_provider: {
    configured: boolean;
    provider: string | null;
    model: string | null;
  };
}

export interface ScenarioSummary {
  id: string;
  title: string;
  description: string;
  applicant_id: number;
  split: string;
  has_transaction_history: boolean;
}

export interface ScenarioDetail extends ScenarioSummary {
  application: JsonRecord;
  transaction_history: JsonRecord[] | null;
}

export interface AgentResult {
  agent?: string;
  status: string;
  applicant_id?: number | null;
  default_probability?: number | null;
  threshold?: number | null;
  predicted_class?: number | null;
  risk_label?: string;
  has_history?: boolean;
  has_transaction_history?: boolean;
  sequence_length?: number;
  error?: string;
  warnings?: string[];
  [key: string]: unknown;
}

export interface BusinessRecommendation {
  recommendation: "approve" | "reject" | "manual_review";
  reason: string;
  rule: string;
  educational_only: boolean;
  model_probability_unchanged: boolean;
  thresholds: {
    decision_threshold: number | null;
    approve_at_or_below: number | null;
    reject_at_or_above: number | null;
    approve_margin: number;
    reject_margin: number;
  };
  [key: string]: unknown;
}

export interface ExplanationResult {
  status: string;
  source?: string;
  summary?: string;
  observations?: string[];
  caveats?: string[];
  recommendation?: string;
  provider?: string | null;
  model?: string | null;
  message?: string | null;
  [key: string]: unknown;
}

export interface EvaluationResult {
  applicant_id: number | null;
  evaluation_status: string;
  application_validation: AgentResult;
  transaction_assessment: AgentResult;
  profile_assessment: AgentResult;
  final_decision: AgentResult;
  business_recommendation: BusinessRecommendation;
  explanation: ExplanationResult;
  statuses: Record<string, string>;
  warnings: string[];
}

export interface MetricBlock {
  source: string | null;
  available: boolean;
  threshold: number | null;
  validation: {
    pr_auc?: number | null;
    roc_auc?: number | null;
    f1_score?: number | null;
    [key: string]: unknown;
  };
  test: {
    pr_auc?: number | null;
    roc_auc?: number | null;
    precision?: number | null;
    recall?: number | null;
    f1_score?: number | null;
    accuracy?: number | null;
    [key: string]: unknown;
  };
  raw?: unknown;
}

export interface MetricsResponse {
  transaction: MetricBlock;
  profile: MetricBlock;
  decision: MetricBlock;
}

export interface RuntimeConfig {
  policy: {
    rule: string;
    approve_margin: number;
    reject_margin: number;
    educational_only: boolean;
  };
  explanation: {
    provider: string | null;
    model: string | null;
    base_url: string | null;
    configured: boolean;
  };
  api: {
    version: string;
    project_root: string;
  };
}
