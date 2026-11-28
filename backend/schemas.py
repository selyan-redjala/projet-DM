"""Pydantic request and response schemas for the API."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EvaluationRequest(BaseModel):
    """One applicant evaluation request."""

    model_config = ConfigDict(extra="forbid")

    applicant_id: Optional[int] = None
    applicant_data: Optional[Dict[str, Any]] = None
    application: Optional[Dict[str, Any]] = None
    transaction_history: Optional[List[Dict[str, Any]]] = None
    user_prompt: Optional[str] = Field(default=None, max_length=2000)
    explanation_enabled: bool = True

    @model_validator(mode="after")
    def validate_application_payload(self) -> "EvaluationRequest":
        """Require application data and reject the training label explicitly."""
        if self.applicant_data is None and self.application is None:
            raise ValueError("Provide 'applicant_data' or 'application'.")
        for payload in (self.applicant_data, self.application):
            if payload and "TARGET" in payload:
                raise ValueError("TARGET is a training label and cannot be submitted.")
        if self.transaction_history and any("TARGET" in row for row in self.transaction_history):
            raise ValueError("TARGET is a training label and cannot be submitted.")
        return self


class HealthResponse(BaseModel):
    status: str
    api_title: str
    models: Dict[str, bool]
    explanation_provider: Dict[str, Any]


class ScenarioSummary(BaseModel):
    id: str
    title: str
    description: str
    applicant_id: int
    split: str
    has_transaction_history: bool


class ScenarioDetail(ScenarioSummary):
    application: Dict[str, Any]
    transaction_history: Optional[List[Dict[str, Any]]]


class MetricsResponse(BaseModel):
    transaction: Dict[str, Any]
    profile: Dict[str, Any]
    decision: Dict[str, Any]


class ConfigResponse(BaseModel):
    policy: Dict[str, Any]
    explanation: Dict[str, Any]
    api: Dict[str, Any]


class EvaluationResponse(BaseModel):
    applicant_id: Optional[int]
    evaluation_status: str
    application_validation: Dict[str, Any]
    transaction_assessment: Dict[str, Any]
    profile_assessment: Dict[str, Any]
    final_decision: Dict[str, Any]
    business_recommendation: Dict[str, Any]
    explanation: Dict[str, Any]
    statuses: Dict[str, str]
    warnings: List[str]


class SyntheticProfileRequest(BaseModel):
    """Parameters for a deterministic, training-only synthetic application."""

    model_config = ConfigDict(extra="forbid")

    seed: int = Field(default=42, ge=0, le=2_147_483_647)
    risk_bias: float = Field(default=0.0, ge=-1.0, le=1.0)
    applicant_id: Optional[int] = None


class SyntheticHistoryRequest(BaseModel):
    """Parameters for a deterministic, training-only synthetic monthly history."""

    model_config = ConfigDict(extra="forbid")

    seed: int = Field(default=42, ge=0, le=2_147_483_647)
    months: int = Field(default=12, ge=1, le=96)
    risk_bias: float = Field(default=0.0, ge=-1.0, le=1.0)
    applicant_id: Optional[int] = None


class PreviewProfileRequest(BaseModel):
    """Application payload to inspect after the exact fitted preprocessing."""

    model_config = ConfigDict(extra="forbid")

    application: Dict[str, Any]

    @model_validator(mode="after")
    def reject_target(self) -> "PreviewProfileRequest":
        if "TARGET" in self.application:
            raise ValueError("TARGET is a training label and cannot be submitted.")
        return self


class PreviewTransactionRequest(BaseModel):
    """Monthly records to inspect after the exact fitted preprocessing."""

    model_config = ConfigDict(extra="forbid")

    history: List[Dict[str, Any]]

    @model_validator(mode="after")
    def reject_target(self) -> "PreviewTransactionRequest":
        if any("TARGET" in record for record in self.history):
            raise ValueError("TARGET is a training label and cannot be submitted.")
        return self


class ExplanationStage(BaseModel):
    """Frozen output fields from one pipeline stage.

    Applicant features, validation payloads and training labels are deliberately
    not part of this model. ``extra=forbid`` makes an over-broad client payload
    fail validation instead of silently leaking raw input into the service.
    """

    model_config = ConfigDict(extra="forbid")

    status: Optional[str] = None
    default_probability: Optional[float] = None
    threshold: Optional[float] = None
    risk_label: Optional[str] = None
    predicted_class: Optional[int] = None
    has_history: Optional[bool] = None


class ExplanationPolicy(BaseModel):
    """Frozen educational policy output exposed to the explanation layer."""

    model_config = ConfigDict(extra="forbid")

    recommendation: str
    reason: Optional[str] = None
    educational_only: Optional[bool] = None


class ExplanationSnapshot(BaseModel):
    """Minimal, read-only context accepted by the explanation endpoint."""

    model_config = ConfigDict(extra="forbid")

    applicant_id: Optional[int] = None
    application_validation: ExplanationStage
    profile_assessment: ExplanationStage
    transaction_assessment: ExplanationStage
    final_decision: ExplanationStage
    business_recommendation: ExplanationPolicy


class AssistantRequest(BaseModel):
    """A restricted frozen-output snapshot plus a grounded explanation question."""

    model_config = ConfigDict(extra="forbid")

    snapshot: ExplanationSnapshot
    user_prompt: Optional[str] = Field(default=None, max_length=2000)
    explanation_enabled: bool = True


class ExplanationResponse(BaseModel):
    """Complete grounded explanation contract returned to the browser."""

    status: str
    source: str
    summary: str
    observations: List[str]
    caveats: List[str]
    recommendation: str
    provider: Optional[str] = None
    model: Optional[str] = None
    message: Optional[str] = None


class ErrorResponse(BaseModel):
    error: str
    message: str
