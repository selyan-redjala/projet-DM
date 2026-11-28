export type JsonRecord = Record<string, unknown>;

export interface AppPreferences {
  theme: "light" | "dark" | "system";
  compact: boolean;
  reducedMotion: boolean;
  showTechnicalIds: boolean;
}

export type WorkspaceKey =
  | "discover"
  | "assess"
  | "explore"
  | "experiment"
  | "assistant"
  | "system";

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

export interface ExplanationStage {
  status?: string | null;
  default_probability?: number | null;
  threshold?: number | null;
  risk_label?: string | null;
  predicted_class?: number | null;
  has_history?: boolean | null;
}

/** Exactly the frozen outputs sent to /api/assistant/explain. */
export interface ExplanationSnapshot {
  applicant_id: number | null;
  application_validation: ExplanationStage;
  profile_assessment: ExplanationStage;
  transaction_assessment: ExplanationStage;
  final_decision: ExplanationStage;
  business_recommendation: {
    recommendation: string;
    reason?: string | null;
    educational_only?: boolean | null;
  };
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

export interface EvaluationPayload {
  applicant_id?: number | null;
  applicant_data?: JsonRecord;
  application?: JsonRecord;
  transaction_history?: JsonRecord[] | null;
  user_prompt?: string | null;
  explanation_enabled?: boolean;
  source_label?: string;
}

export interface AssessmentRecord {
  id: string;
  label: string;
  createdAt: string;
  result: EvaluationResult;
  request: EvaluationPayload;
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
    project_root: string | null;
  };
}

export interface ProfileFeature {
  name: string;
  type: "numeric" | "categorical";
  group: string;
  description: string;
  median?: number | null;
  p05?: number | null;
  p25?: number | null;
  p75?: number | null;
  p95?: number | null;
  missing_rate?: number | null;
  categories?: unknown[];
  probabilities?: number[] | null;
  warning?: string | null;
  derived?: boolean;
}

export interface ProfileCatalog {
  source: string;
  input_count: number;
  transformed_count: number;
  excluded_columns: string[];
  preprocessing: JsonRecord;
  days_employed_special_handling: JsonRecord;
  split_sizes: JsonRecord;
  model_type: string | null;
  hyperparameters: JsonRecord;
  threshold: number | null;
  threshold_rule: string | null;
  features: ProfileFeature[];
}

export interface TransactionFeature {
  name: string;
  type: "binary" | "numeric";
  description: string;
  log_transform: boolean;
  training_imputation: boolean;
  training_median?: number | null;
  robust_center?: number | null;
  robust_iqr?: number | null;
}

export interface TransactionCatalog {
  source: string;
  features: TransactionFeature[];
  feature_count: number;
  numeric_count: number;
  binary_count: number;
  log_feature_count: number;
  max_sequence_length: number;
  padding_value: number;
  scaling_method: string | null;
  log_transformation: string | null;
  imputation_method: string | null;
  status_probabilities: Record<string, number>;
  threshold: number | null;
}

export interface DecisionCatalog {
  model_type: string | null;
  feature_order: string[];
  excluded_columns: string[];
  hyperparameters: JsonRecord;
  threshold: number | null;
  threshold_rule: string | null;
  preprocessing: JsonRecord;
  coefficients: number[] | null;
  intercept: number | null;
  coefficients_available: boolean;
  provenance: JsonRecord;
}

export interface MetricDetailBlock {
  label: string;
  test: JsonRecord;
  validation: JsonRecord;
  test_applicants: number;
}

export interface MetricsDetail {
  profile: MetricDetailBlock;
  transaction: MetricDetailBlock;
  decision: MetricDetailBlock;
  decision_at_default_05: JsonRecord;
  profile_at_default_05: JsonRecord;
  baselines: JsonRecord;
  notes: Record<string, string>;
}

export interface FeatureImportanceRow {
  feature: string;
  mdi_importance: number;
  perm_importance_mean: number;
  perm_importance_std: number;
}

export interface ThresholdPoint {
  threshold: number;
  precision: number;
  recall: number;
  f1_score: number;
}

export interface CatalogResponse {
  profile: ProfileCatalog;
  transaction: TransactionCatalog;
  decision: DecisionCatalog;
  metrics: MetricsDetail;
  feature_importance: FeatureImportanceRow[];
  threshold_curve: ThresholdPoint[];
  sources: Record<string, string>;
}

export interface AgentDiagnostics {
  artifacts_present: Record<string, boolean>;
  artifact_ready: boolean;
  preprocessing_ready: boolean;
  model_loaded: boolean;
  inference_ready: boolean;
  observed_status?: string;
  error?: string;
}

export interface LLMDiagnostics {
  configured: boolean;
  provider: string | null;
  model: string | null;
  base_url: string | null;
  reachability: string;
  message?: string;
  available_models?: string[];
  checked_at?: string;
}

export interface DiagnosticsResponse {
  checked_at: string;
  method: string;
  agents: {
    profile_agent: AgentDiagnostics;
    transaction_agent: AgentDiagnostics;
    decision_agent: AgentDiagnostics;
  };
  llm: LLMDiagnostics;
}

export interface SyntheticProfileResponse {
  application: JsonRecord;
  metadata: JsonRecord;
}

export interface SyntheticHistoryResponse {
  history: JsonRecord[];
  metadata: JsonRecord;
}

export interface PreviewProfileResponse {
  status: string;
  source?: string;
  input_count: number;
  transformed_count: number;
  sample_features: Array<{ feature: string; value: number }>;
  sparse: boolean;
  anomaly_flags?: number[];
}

export interface ComparisonSeries {
  name: string;
  original: Array<number | null>;
  transformed: number[];
}

export interface PreviewTransactionResponse {
  status: "ok" | "no_history";
  metadata: JsonRecord;
  sequence_shape?: [number, number];
  sequence?: number[][];
  feature_names?: string[];
  comparisons?: ComparisonSeries[];
  padding?: {
    max_length: number;
    pad_value: number;
    padded_shape: [number, number];
    pad_rows: number;
    example_pad_row: number[];
  };
}

export interface DocumentSummary {
  id: string;
  title: string;
  available: boolean;
}

export interface DocumentDetail {
  id: string;
  title: string;
  content: string;
}
