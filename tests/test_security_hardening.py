"""Regression tests for safe errors, public redaction and limiter cleanup."""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from types import SimpleNamespace
from typing import Any, Dict, Iterator

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.app import app
from backend.diagnostics import DiagnosticsService
from backend.security import InMemoryRateLimiter


class StubCoordinator:
    """Avoid model loading while exercising API request paths."""

    def evaluate(self, request: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "applicant_id": request.get("applicant_id"),
            "evaluation_status": "completed",
            "application_validation": {"status": "valid"},
            "transaction_assessment": {"status": "no_history"},
            "profile_assessment": {"status": "predicted"},
            "final_decision": {"status": "predicted"},
            "business_recommendation": {"recommendation": "manual_review"},
            "explanation": {"status": "not_configured"},
            "statuses": {
                "application_validation": "valid",
                "profile_agent": "predicted",
                "transaction_agent": "no_history",
                "decision_agent": "predicted",
            },
            "warnings": [],
        }


@pytest.fixture
def api() -> Iterator[TestClient]:
    """Isolate shared app state from pytest 9 monkeypatch/State interactions."""
    original_settings = app.state.settings
    original_limiter = app.state.rate_limiter
    original_llm = getattr(app.state, "llm_service", None)
    app.state.rate_limiter = InMemoryRateLimiter()
    app.state.llm_service = SimpleNamespace(
        is_configured=False, model=None, base_url=None
    )
    yield TestClient(app, raise_server_exceptions=False)
    app.state.settings = original_settings
    app.state.rate_limiter = original_limiter
    if original_llm is None:
        try:
            del app.state.llm_service
        except (AttributeError, KeyError):
            pass
    else:
        app.state.llm_service = original_llm


def _set_limits(**limits: int) -> None:
    app.state.settings = replace(
        app.state.settings,
        rate_limits=replace(app.state.settings.rate_limits, **limits),
    )


@pytest.mark.parametrize(
    ("error", "status", "code", "public_message"),
    [
        (
            ValueError("SECRET /private/value-error"),
            400,
            "invalid_request",
            "The request could not be processed.",
        ),
        (
            KeyError("SECRET /private/key-error"),
            404,
            "not_found",
            "The requested resource was not found.",
        ),
        (
            FileNotFoundError("SECRET /private/missing.joblib"),
            503,
            "artifact_or_data_unavailable",
            "A required artifact or dataset is unavailable.",
        ),
        (
            RuntimeError("SECRET /private/unhandled"),
            500,
            "internal_error",
            "An internal error occurred.",
        ),
    ],
)
def test_public_errors_are_generic_and_details_are_logged(
    api: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    error: Exception,
    status: int,
    code: str,
    public_message: str,
) -> None:
    caplog.set_level(logging.WARNING, logger="backend.app")

    def boom() -> Dict[str, Any]:
        raise error

    monkeypatch.setattr(app.state.metrics_service, "get_summary", boom)
    response = api.get("/api/metrics")

    assert response.status_code == status
    body = response.json()
    assert set(body) == {"error", "message"}
    assert body["error"] == code
    assert body["message"] == public_message
    assert "SECRET" not in response.text
    assert "/private" not in response.text
    assert "SECRET" in caplog.text


def test_validation_errors_omit_submitted_values_but_keep_field_paths(
    api: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING, logger="backend.app")
    response = api.post(
        "/api/evaluate",
        json={
            "applicant_id": "SENTINEL_VALUE",
            "applicant_data": {"AMT_CREDIT": 1000},
        },
    )

    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "validation_error"
    assert "applicant_id" in body["message"]
    assert "SENTINEL_VALUE" not in response.text
    assert '"input"' not in response.text
    assert '"ctx"' not in response.text
    # The full Pydantic error, including the submitted value, is private.
    assert "SENTINEL_VALUE" in caplog.text


def test_target_validation_message_remains_actionable(api: TestClient) -> None:
    response = api.post("/api/evaluate", json={"applicant_data": {"TARGET": 1}})

    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"
    assert "TARGET" in response.json()["message"]


def test_preview_failure_details_are_logged_not_returned(
    api: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.WARNING, logger="backend.app")

    def boom(_application: Dict[str, Any]) -> Dict[str, Any]:
        raise ValueError("SECRET /private/preview-value")

    monkeypatch.setattr(app.state.synthetic_service, "preview_profile", boom)
    response = api.post("/api/preview/profile", json={"application": {}})

    assert response.status_code == 422
    assert response.json() == {"detail": "Application could not be preprocessed."}
    assert "SECRET" not in response.text
    assert "SECRET" in caplog.text


def test_public_health_and_config_never_expose_provider_details(api: TestClient) -> None:
    app.state.llm_service = SimpleNamespace(
        is_configured=True,
        model="secret-model",
        base_url="http://secret-provider",
    )

    health_response = api.get("/api/health")
    config_response = api.get("/api/config")

    assert health_response.status_code == 200
    health = health_response.json()
    assert health["status"] == "ok"
    assert health["api_title"]
    assert set(health["models"]) == {
        "transaction_agent",
        "profile_agent",
        "decision_agent",
    }
    assert health["explanation_provider"]["configured"] is True
    assert health["explanation_provider"]["provider"] is None
    assert health["explanation_provider"]["model"] is None

    assert config_response.status_code == 200
    config = config_response.json()
    assert config["policy"]["educational_only"] is True
    assert config["api"]["version"]
    assert config["api"]["project_root"] is None
    assert config["explanation"]["configured"] is True
    assert config["explanation"]["provider"] is None
    assert config["explanation"]["model"] is None
    assert config["explanation"]["base_url"] is None

    for secret in ("secret-model", "http://secret-provider"):
        assert secret not in health_response.text
        assert secret not in config_response.text


def test_operator_diagnostics_still_receives_provider_details(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    app.state.settings = replace(app.state.settings, operator_token="operator-secret")
    full_llm = {
        "configured": True,
        "provider": "ollama",
        "model": "secret-model",
        "base_url": "http://secret-provider",
        "reachability": "reachable",
    }
    monkeypatch.setattr(
        DiagnosticsService, "llm_status", staticmethod(lambda *_a, **_k: full_llm)
    )
    monkeypatch.setattr(
        app.state.diagnostics_service,
        "probe",
        lambda refresh=False: {"checked_at": "2026-01-01T00:00:00+00:00", "agents": {}},
    )

    response = api.get(
        "/api/diagnostics?probe_llm=true",
        headers={"Authorization": "Bearer operator-secret"},
    )

    assert response.status_code == 200
    assert response.json()["llm"] == full_llm
    assert "secret-model" in response.text


def test_rate_limiter_prunes_expired_buckets(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = {"now": 1000.0}
    monkeypatch.setattr("backend.security.time.monotonic", lambda: clock["now"])
    limiter = InMemoryRateLimiter(max_keys=8, cleanup_budget=2)

    limiter.check("evaluate:a", 5, window_seconds=10)
    limiter.check("preview:b", 5, window_seconds=10)
    assert limiter.bucket_count() == 2

    clock["now"] += 11
    assert limiter.prune_expired(window_seconds=10) == 2
    assert limiter.bucket_count() == 0


def test_rate_limiter_sweeps_stale_buckets_during_checks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = {"now": 1000.0}
    monkeypatch.setattr("backend.security.time.monotonic", lambda: clock["now"])
    limiter = InMemoryRateLimiter(max_keys=8, cleanup_budget=2)

    limiter.check("evaluate:a", 5, window_seconds=10)
    clock["now"] += 11
    limiter.check("preview:b", 5, window_seconds=10)

    assert limiter.bucket_count() == 1


def test_rate_limiter_bounds_key_count() -> None:
    limiter = InMemoryRateLimiter(max_keys=2, cleanup_budget=1)

    for index in range(5):
        limiter.check(f"evaluate:client-{index}", 5)

    assert limiter.bucket_count() <= 2


def test_rate_limiter_is_thread_safe() -> None:
    limiter = InMemoryRateLimiter()
    limit = 5

    def attempt(_index: int) -> str:
        try:
            limiter.check("evaluate:shared", limit)
            return "ok"
        except HTTPException:
            return "limited"

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(attempt, range(32)))

    assert results.count("ok") == limit
    assert results.count("limited") == 32 - limit
    assert limiter.bucket_count() == 1


def test_forwarded_headers_do_not_change_rate_limit_identity(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _set_limits(evaluate_per_minute=1)
    app.state.rate_limiter.clear()
    monkeypatch.setattr(app.state, "coordinator", StubCoordinator(), raising=False)
    payload = {"applicant_data": {"AMT_CREDIT": 1000}}

    first = api.post(
        "/api/evaluate",
        json=payload,
        headers={"X-Forwarded-For": "203.0.113.10"},
    )
    second = api.post(
        "/api/evaluate",
        json=payload,
        headers={"X-Forwarded-For": "203.0.113.11"},
    )

    assert first.status_code == 200
    assert second.status_code == 429
