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


class ErrorResponse(BaseModel):
    error: str
    message: str
