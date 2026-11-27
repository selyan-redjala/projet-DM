"""FastAPI application exposing the deterministic multi-agent workflow."""

from __future__ import annotations

import threading
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from agents.coordinator import BusinessPolicy
from agents.coordinator.coordinator import Coordinator
from backend.config import Settings
from backend.demo import DemoScenarioService
from backend.metrics import MetricsService
from backend.schemas import (
    ConfigResponse,
    ErrorResponse,
    EvaluationRequest,
    EvaluationResponse,
    HealthResponse,
    MetricsResponse,
    ScenarioDetail,
    ScenarioSummary,
)
from src.common.config import PROJECT_ROOT
from src.common.explanation import ExplanationService
from src.common.ollama import OllamaLLMService

API_VERSION = "1.0.0"
_NULL_COORDINATOR = object()

settings = Settings.load()
app = FastAPI(
    title=settings.api_title,
    version=API_VERSION,
    description="Deterministic multi-agent credit-risk evaluation with optional grounded explanations.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.state.coordinator = _NULL_COORDINATOR
app.state.coordinator_lock = threading.Lock()
app.state.llm_service = OllamaLLMService.from_env()
app.state.demo_service = DemoScenarioService()
app.state.metrics_service = MetricsService()


def _get_coordinator() -> Coordinator:
    """Create the coordinator lazily so importing the API needs no model load."""
    if app.state.coordinator is _NULL_COORDINATOR:
        with app.state.coordinator_lock:
            if app.state.coordinator is _NULL_COORDINATOR:
                app.state.coordinator = Coordinator(
                    explanation_service=ExplanationService(app.state.llm_service)
                )
    return app.state.coordinator


def _error(status_code: int, error: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error=error, message=message).model_dump(),
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    return _error(422, "validation_error", str(exc.errors()))


@app.exception_handler(KeyError)
async def key_error_handler(_request: Request, exc: KeyError) -> JSONResponse:
    return _error(404, "not_found", str(exc))


@app.exception_handler(FileNotFoundError)
async def file_not_found_handler(_request: Request, exc: FileNotFoundError) -> JSONResponse:
    return _error(503, "artifact_or_data_unavailable", str(exc))


@app.exception_handler(ValueError)
async def value_error_handler(_request: Request, exc: ValueError) -> JSONResponse:
    return _error(400, "invalid_request", str(exc))


@app.exception_handler(Exception)
async def unexpected_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    return _error(500, "internal_error", f"{type(exc).__name__}: {exc}")


@app.get("/api/health", response_model=HealthResponse)
def health() -> Dict[str, Any]:
    """Report API readiness and local artifact availability."""
    from agents.decision_agent.config import decision_artifact_paths
    from agents.profile_agent.config import MODEL_PATH as PROFILE_MODEL_PATH
    from agents.transaction_agent.config import MODEL_PATH as TRANSACTION_MODEL_PATH

    llm = app.state.llm_service
    return {
        "status": "ok",
        "api_title": settings.api_title,
        "models": {
            "transaction_agent": TRANSACTION_MODEL_PATH.exists(),
            "profile_agent": PROFILE_MODEL_PATH.exists(),
            "decision_agent": decision_artifact_paths()["pipeline"].exists(),
        },
        "explanation_provider": {
            "configured": llm.is_configured,
            "provider": "ollama" if llm.is_configured else None,
            "model": llm.model if llm.is_configured else None,
        },
    }


@app.get("/api/scenarios", response_model=list[ScenarioSummary])
def list_scenarios() -> list[Dict[str, Any]]:
    """List real-applicant demonstration scenarios."""
    return DemoScenarioService.list_scenarios()


@app.get("/api/scenarios/{scenario_id}", response_model=ScenarioDetail)
def get_scenario(scenario_id: str) -> Dict[str, Any]:
    """Return one real applicant record and its optional monthly history."""
    return app.state.demo_service.get_scenario(scenario_id)


@app.post("/api/scenarios/{scenario_id}/evaluate", response_model=EvaluationResponse)
def evaluate_scenario(scenario_id: str) -> Dict[str, Any]:
    """Run the full workflow against a stored real-applicant scenario."""
    scenario = app.state.demo_service.get_scenario(scenario_id)
    request = EvaluationRequest(
        applicant_id=scenario["applicant_id"],
        applicant_data=scenario["application"],
        transaction_history=scenario["transaction_history"],
    )
    return _get_coordinator().evaluate(request.model_dump())


@app.post("/api/evaluate", response_model=EvaluationResponse)
def evaluate(payload: EvaluationRequest) -> Dict[str, Any]:
    """Evaluate a supplied application through the deterministic coordinator."""
    return _get_coordinator().evaluate(payload.model_dump())


@app.get("/api/metrics", response_model=MetricsResponse)
def metrics() -> Dict[str, Any]:
    """Return saved evaluation metrics for all trained agents."""
    return app.state.metrics_service.get_summary()


@app.get("/api/config", response_model=ConfigResponse)
def runtime_config() -> Dict[str, Any]:
    """Expose non-secret runtime configuration used by the UI."""
    policy = BusinessPolicy()
    llm = app.state.llm_service
    return {
        "policy": {
            "rule": "configurable_educational_policy_v1",
            "approve_margin": policy.config.approve_margin,
            "reject_margin": policy.config.reject_margin,
            "educational_only": True,
        },
        "explanation": {
            "provider": "ollama" if llm.is_configured else None,
            "model": llm.model if llm.is_configured else None,
            "base_url": llm.base_url if llm.is_configured else None,
            "configured": llm.is_configured,
        },
        "api": {
            "version": API_VERSION,
            "project_root": str(PROJECT_ROOT),
        },
    }
