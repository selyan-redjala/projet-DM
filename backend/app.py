"""FastAPI application exposing the deterministic multi-agent workflow."""

from __future__ import annotations

import logging
import threading
from typing import Any, Dict

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from agents.coordinator import BusinessPolicy
from agents.coordinator.coordinator import Coordinator
from backend.catalog import CatalogService
from backend.config import Settings
from backend.demo import DemoScenarioService
from backend.diagnostics import DiagnosticsService
from backend.docs import DocumentationService
from backend.metrics import MetricsService
from backend.schemas import (
    AssistantRequest,
    ConfigResponse,
    ErrorResponse,
    EvaluationRequest,
    EvaluationResponse,
    ExplanationResponse,
    HealthResponse,
    MetricsResponse,
    PreviewProfileRequest,
    PreviewTransactionRequest,
    ScenarioDetail,
    ScenarioSummary,
    SyntheticHistoryRequest,
    SyntheticProfileRequest,
)
from backend.security import InMemoryRateLimiter, operator_authorized, rate_limit
from backend.synthetic import SyntheticService
from src.common.explanation import ExplanationService
from src.common.ollama import OllamaLLMService

API_VERSION = "1.0.0"
_NULL_COORDINATOR = object()
_logger = logging.getLogger(__name__)

# Public error messages are deliberately generic. Exception details, paths and
# submitted values are logged server-side only.
_PUBLIC_MESSAGES = {
    "validation": "The request payload is invalid.",
    "not_found": "The requested resource was not found.",
    "unavailable": "A required artifact or dataset is unavailable.",
    "invalid_request": "The request could not be processed.",
    "internal": "An internal error occurred.",
}

# The explanation service may retain provider metadata internally. Only this
# fixed allowlist is permitted to reach anonymous assistant API callers.
_ASSISTANT_PUBLIC_FAILURE_MESSAGE = (
    "Explanation provider is unavailable; showing a deterministic summary."
)
_ASSISTANT_SAFE_MESSAGES = frozenset(
    {
        "Explanation was disabled by the request.",
        "No explanation provider is configured; using deterministic summary.",
    }
)
_ASSISTANT_ALLOWED_STATUSES = frozenset(
    {
        "generated",
        "disabled",
        "not_configured",
        "unavailable",
        "timeout",
        "malformed_response",
    }
)
_ASSISTANT_ALLOWED_SOURCES = frozenset({"language_model", "deterministic_fallback"})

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

app.state.settings = settings
app.state.rate_limiter = InMemoryRateLimiter()
app.state.coordinator = _NULL_COORDINATOR
app.state.coordinator_lock = threading.Lock()
app.state.llm_service = OllamaLLMService.from_env()
app.state.demo_service = DemoScenarioService()
app.state.metrics_service = MetricsService()
app.state.catalog_service = CatalogService()
app.state.synthetic_service = SyntheticService(app.state.catalog_service)
app.state.diagnostics_service = DiagnosticsService()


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


def _public_explanation(result: Dict[str, Any]) -> Dict[str, Any]:
    """Strip provider metadata and provider-derived text at the API boundary.

    ``ExplanationService`` may keep provider/model/message internally for
    debugging, but anonymous callers receive only the documented response keys.
    Successful generated text is preserved; provider failures get a fixed,
    generic message while the deterministic fallback summary remains useful.
    """
    raw_status = str(result.get("status") or "unavailable")
    status = (
        raw_status
        if raw_status in _ASSISTANT_ALLOWED_STATUSES
        else "unavailable"
    )
    raw_source = str(result.get("source") or "deterministic_fallback")
    source = (
        raw_source
        if raw_source in _ASSISTANT_ALLOWED_SOURCES
        else "deterministic_fallback"
    )
    raw_message = result.get("message")
    if status == "generated":
        message = None
    elif isinstance(raw_message, str) and raw_message in _ASSISTANT_SAFE_MESSAGES:
        message = raw_message
    else:
        message = _ASSISTANT_PUBLIC_FAILURE_MESSAGE
    return {
        "status": status,
        "source": source,
        "summary": str(result.get("summary") or ""),
        "observations": list(result.get("observations") or []),
        "caveats": list(result.get("caveats") or []),
        "recommendation": str(result.get("recommendation") or ""),
        "provider": None,
        "model": None,
        "message": message,
    }


def _safe_validation_errors(exc: RequestValidationError) -> list[Dict[str, Any]]:
    """Keep actionable field paths/messages; drop input values and context."""
    return [
        {
            "loc": [str(part) for part in error.get("loc", ())],
            "type": str(error.get("type", "")),
            "msg": str(error.get("msg", "Invalid value.")),
        }
        for error in exc.errors()
    ]


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Full Pydantic errors may contain submitted values; keep them in logs only.
    _logger.warning(
        "Validation failed on %s %s: %s", request.method, request.url.path, exc.errors()
    )
    return _error(422, "validation_error", str(_safe_validation_errors(exc)))


@app.exception_handler(KeyError)
async def key_error_handler(request: Request, exc: KeyError) -> JSONResponse:
    _logger.warning(
        "Missing resource on %s %s: %s",
        request.method,
        request.url.path,
        exc,
        exc_info=exc,
    )
    return _error(404, "not_found", _PUBLIC_MESSAGES["not_found"])


@app.exception_handler(FileNotFoundError)
async def file_not_found_handler(request: Request, exc: FileNotFoundError) -> JSONResponse:
    _logger.error(
        "Required artifact or dataset unavailable on %s %s: %s",
        request.method,
        request.url.path,
        exc,
        exc_info=exc,
    )
    return _error(503, "artifact_or_data_unavailable", _PUBLIC_MESSAGES["unavailable"])


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    _logger.warning(
        "Invalid request on %s %s: %s",
        request.method,
        request.url.path,
        exc,
        exc_info=exc,
    )
    return _error(400, "invalid_request", _PUBLIC_MESSAGES["invalid_request"])


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
    _logger.exception(
        "Unhandled exception on %s %s", request.method, request.url.path
    )
    return _error(500, "internal_error", _PUBLIC_MESSAGES["internal"])


@app.get("/api/health", response_model=HealthResponse)
def health() -> Dict[str, Any]:
    """Report API readiness and local artifact availability."""
    from agents.decision_agent.config import decision_artifact_paths
    from agents.profile_agent.config import MODEL_PATH as PROFILE_MODEL_PATH
    from agents.transaction_agent.config import MODEL_PATH as TRANSACTION_MODEL_PATH

    configured = bool(getattr(app.state.llm_service, "is_configured", False))
    return {
        "status": "ok",
        "api_title": settings.api_title,
        "models": {
            "transaction_agent": TRANSACTION_MODEL_PATH.exists(),
            "profile_agent": PROFILE_MODEL_PATH.exists(),
            "decision_agent": decision_artifact_paths()["pipeline"].exists(),
        },
        # Provider identity is operator-only via authenticated diagnostics.
        "explanation_provider": {
            "configured": configured,
            "provider": None,
            "model": None,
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


@app.post(
    "/api/scenarios/{scenario_id}/evaluate",
    response_model=EvaluationResponse,
    dependencies=[Depends(rate_limit("evaluate", "evaluate_per_minute"))],
)
def evaluate_scenario(scenario_id: str) -> Dict[str, Any]:
    """Run the full workflow against a stored real-applicant scenario."""
    scenario = app.state.demo_service.get_scenario(scenario_id)
    request = EvaluationRequest(
        applicant_id=scenario["applicant_id"],
        applicant_data=scenario["application"],
        transaction_history=scenario["transaction_history"],
    )
    return _get_coordinator().evaluate(request.model_dump())


@app.post(
    "/api/evaluate",
    response_model=EvaluationResponse,
    dependencies=[Depends(rate_limit("evaluate", "evaluate_per_minute"))],
)
def evaluate(payload: EvaluationRequest) -> Dict[str, Any]:
    """Evaluate a supplied application through the deterministic coordinator."""
    return _get_coordinator().evaluate(payload.model_dump())


@app.get("/api/metrics", response_model=MetricsResponse)
def metrics() -> Dict[str, Any]:
    """Return saved evaluation metrics for all trained agents."""
    return app.state.metrics_service.get_summary()


@app.get("/api/docs")
def list_documents() -> Dict[str, Any]:
    """List allowlisted project documents available to the in-app reader."""
    return {"documents": DocumentationService.list_documents()}


@app.get("/api/docs/{document_id}")
def get_document(document_id: str) -> Dict[str, Any]:
    """Return one allowlisted project document as plain text."""
    return DocumentationService.get_document(document_id)


@app.get("/api/config", response_model=ConfigResponse)
def runtime_config() -> Dict[str, Any]:
    """Expose non-secret runtime configuration used by the UI."""
    policy = BusinessPolicy()
    configured = bool(getattr(app.state.llm_service, "is_configured", False))
    return {
        "policy": {
            "rule": "configurable_educational_policy_v1",
            "approve_margin": policy.config.approve_margin,
            "reject_margin": policy.config.reject_margin,
            "educational_only": True,
        },
        # Anonymous callers keep the boolean UI needs, but never receive
        # provider/model/base-URL details; those remain operator-only.
        "explanation": {
            "provider": None,
            "model": None,
            "base_url": None,
            "configured": configured,
        },
        "api": {
            "version": API_VERSION,
            # Kept for shape compatibility with the frontend; local paths are
            # never returned to external callers.
            "project_root": None,
        },
    }


@app.get("/api/catalog")
def catalog() -> Dict[str, Any]:
    """Return real schemas, saved metrics and saved evaluation evidence."""
    return app.state.catalog_service.get_catalog()


@app.post(
    "/api/synthetic/profile",
    dependencies=[Depends(rate_limit("synthetic", "synthetic_per_minute"))],
)
def synthetic_profile(payload: SyntheticProfileRequest) -> Dict[str, Any]:
    """Generate a synthetic application from training-only metadata."""
    return app.state.synthetic_service.generate_profile(
        seed=payload.seed,
        risk_bias=payload.risk_bias,
        applicant_id=payload.applicant_id,
    )


@app.post(
    "/api/synthetic/history",
    dependencies=[Depends(rate_limit("synthetic", "synthetic_per_minute"))],
)
def synthetic_history(payload: SyntheticHistoryRequest) -> Dict[str, Any]:
    """Generate a coherent synthetic monthly credit-card history."""
    return app.state.synthetic_service.generate_history(
        seed=payload.seed,
        months=payload.months,
        risk_bias=payload.risk_bias,
        applicant_id=payload.applicant_id,
    )


@app.post(
    "/api/preview/profile",
    dependencies=[Depends(rate_limit("preview", "preview_per_minute"))],
)
def preview_profile(payload: PreviewProfileRequest) -> Dict[str, Any]:
    """Run the exact fitted profile preprocessing without scoring the applicant."""
    try:
        return app.state.synthetic_service.preview_profile(payload.application)
    except (KeyError, TypeError, ValueError) as exc:
        _logger.warning("Profile preview preprocessing failed: %s", exc, exc_info=exc)
        raise HTTPException(
            status_code=422, detail="Application could not be preprocessed."
        ) from exc


@app.post(
    "/api/preview/transaction",
    dependencies=[Depends(rate_limit("preview", "preview_per_minute"))],
)
def preview_transaction(payload: PreviewTransactionRequest) -> Dict[str, Any]:
    """Run the exact fitted GRU preprocessing without scoring the history."""
    try:
        return app.state.synthetic_service.preview_transaction(payload.history)
    except (KeyError, TypeError, ValueError) as exc:
        _logger.warning("Transaction preview preprocessing failed: %s", exc, exc_info=exc)
        raise HTTPException(
            status_code=422, detail="History could not be preprocessed."
        ) from exc


@app.get(
    "/api/diagnostics",
    dependencies=[Depends(rate_limit("diagnostics", "diagnostics_per_minute"))],
)
def diagnostics(
    request: Request, refresh: bool = False, probe_llm: bool = False
) -> Dict[str, Any]:
    """Return safe readiness booleans publicly, live details to operators."""
    is_operator = operator_authorized(request)
    # Public callers cannot force live model or provider probes.
    refresh = refresh and is_operator
    probe_llm = probe_llm and is_operator
    result = app.state.diagnostics_service.probe(refresh=refresh)
    response = dict(result)
    if is_operator:
        response["llm"] = DiagnosticsService.llm_status(
            app.state.llm_service, probe=probe_llm
        )
    else:
        response = DiagnosticsService.public_summary(response, app.state.llm_service)
    return response


@app.post(
    "/api/assistant/explain",
    response_model=ExplanationResponse,
    dependencies=[Depends(rate_limit("assistant", "assistant_per_minute"))],
)
def assistant_explain(payload: AssistantRequest) -> Dict[str, Any]:
    """Explain a frozen evaluation snapshot without modifying its outputs."""
    service = ExplanationService(app.state.llm_service)
    result = service.explain(
        payload.snapshot.model_dump(),
        user_prompt=payload.user_prompt,
        enabled=payload.explanation_enabled,
    )
    return _public_explanation(result)
