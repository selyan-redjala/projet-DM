"""Regression tests for public API redaction, operator diagnostics and limits."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, Iterator

import pytest
from fastapi.testclient import TestClient

from backend.app import app
from backend.diagnostics import DiagnosticsService
from backend.security import InMemoryRateLimiter
from src.common.config import PROJECT_ROOT


class StubCoordinator:
    """Avoid model loading while testing request-path controls."""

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
    """Isolate shared app state from other test modules.

    Some existing tests use pytest 9 ``monkeypatch`` on Starlette ``State``,
    whose values live in ``_state`` rather than ``__dict__``; those patches are
    removed on teardown. This fixture installs and restores the state these
    security tests need instead of depending on test order.
    """
    original_settings = app.state.settings
    original_limiter = app.state.rate_limiter
    original_llm = getattr(app.state, "llm_service", None)
    app.state.rate_limiter = InMemoryRateLimiter()
    app.state.llm_service = SimpleNamespace(
        is_configured=False, model=None, base_url=None
    )
    yield TestClient(app)
    app.state.settings = original_settings
    app.state.rate_limiter = original_limiter
    if original_llm is None:
        try:
            del app.state.llm_service
        except (AttributeError, KeyError):
            pass
    else:
        app.state.llm_service = original_llm


def _set_token(token: str | None) -> None:
    app.state.settings = replace(app.state.settings, operator_token=token)


def _set_limits(**limits: int) -> None:
    app.state.settings = replace(
        app.state.settings,
        rate_limits=replace(app.state.settings.rate_limits, **limits),
    )


def _probe_report() -> Dict[str, Any]:
    root = str(PROJECT_ROOT)
    return {
        "checked_at": "2026-01-01T00:00:00+00:00",
        "method": "live_probe",
        "agents": {
            "profile_agent": {
                "artifacts_present": {"model": True},
                "artifact_ready": True,
                "preprocessing_ready": True,
                "model_loaded": False,
                "inference_ready": False,
                "observed_status": "model_unavailable",
                "error": f"Could not read {root}\\private_model.joblib",
            },
            "transaction_agent": {
                "artifacts_present": {"model": False},
                "artifact_ready": False,
                "preprocessing_ready": False,
                "model_loaded": False,
                "inference_ready": False,
            },
            "decision_agent": {
                "artifacts_present": {"pipeline": True},
                "artifact_ready": True,
                "preprocessing_ready": True,
                "model_loaded": True,
                "inference_ready": True,
                "observed_status": "predicted",
            },
        },
    }


def test_config_omits_absolute_project_root(api: TestClient) -> None:
    response = api.get("/api/config")

    assert response.status_code == 200
    body = response.json()
    assert body["api"]["version"]
    assert body["api"]["project_root"] is None
    assert body["policy"]["educational_only"] is True
    assert body["explanation"]["configured"] is False
    assert str(PROJECT_ROOT) not in response.text
    assert "OPERATOR_TOKEN" not in response.text


def test_metrics_omit_raw_reports_and_absolute_paths(api: TestClient) -> None:
    response = api.get("/api/metrics")

    assert response.status_code == 200
    body = response.json()
    for name in ("transaction", "profile", "decision"):
        block = body[name]
        assert block["available"] is True
        assert block["threshold"] > 0
        assert block["raw"] is None
        assert block["validation"] and block["test"]
        source = block["source"]
        assert source is None or (
            not Path(source).is_absolute() and ":\\" not in source
        )

    encoded_root = str(PROJECT_ROOT).replace("\\", "\\\\")
    assert str(PROJECT_ROOT) not in response.text
    assert encoded_root not in response.text
    assert "classification_report" not in response.text
    assert "metrics_at_selected_threshold" not in response.text


def test_public_diagnostics_are_redacted_and_do_not_run_live_probes(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[bool] = []

    def fake_probe(refresh: bool = False) -> Dict[str, Any]:
        calls.append(refresh)
        return _probe_report()

    monkeypatch.setattr(app.state.diagnostics_service, "probe", fake_probe)

    def forbidden(*_args: Any, **_kwargs: Any) -> None:
        raise AssertionError("Public callers must not run the LLM probe")

    monkeypatch.setattr(DiagnosticsService, "llm_status", staticmethod(forbidden))
    monkeypatch.setattr(
        app.state,
        "llm_service",
        SimpleNamespace(
            is_configured=True,
            model="secret-model",
            base_url="http://secret-provider",
        ),
        raising=False,
    )

    response = api.get("/api/diagnostics?refresh=true&probe_llm=true")

    assert response.status_code == 200
    assert calls == [False]
    data = response.json()
    assert data["method"] == "public_summary"
    assert data["agents"]["profile_agent"]["inference_ready"] is False
    assert data["agents"]["decision_agent"]["inference_ready"] is True
    assert data["llm"]["provider"] is None
    assert data["llm"]["model"] is None
    assert data["llm"]["base_url"] is None
    assert data["llm"]["reachability"] == "operator_only"
    assert "available_models" not in data["llm"]
    assert all("error" not in agent for agent in data["agents"].values())
    for secret in ("secret-model", "http://secret-provider", str(PROJECT_ROOT)):
        assert secret not in response.text


def test_operator_token_unlocks_full_diagnostics(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _set_token("operator-secret")
    calls: list[bool] = []

    def fake_probe(refresh: bool = False) -> Dict[str, Any]:
        calls.append(refresh)
        return _probe_report()

    full_llm = {
        "configured": True,
        "provider": "ollama",
        "model": "llama3.2",
        "base_url": "http://127.0.0.1:11434",
        "reachability": "reachable",
    }
    monkeypatch.setattr(app.state.diagnostics_service, "probe", fake_probe)
    monkeypatch.setattr(
        DiagnosticsService, "llm_status", staticmethod(lambda *_a, **_k: full_llm)
    )

    public = api.get("/api/diagnostics?refresh=true")
    wrong = api.get(
        "/api/diagnostics?refresh=true",
        headers={"Authorization": "Bearer wrong-token"},
    )
    operator = api.get(
        "/api/diagnostics?refresh=true",
        headers={"Authorization": "Bearer operator-secret"},
    )

    assert public.json()["method"] == "public_summary"
    assert wrong.json()["method"] == "public_summary"
    assert operator.status_code == 200
    assert operator.json()["llm"] == full_llm
    assert calls == [False, False, True]


def test_operator_mode_fails_closed_when_token_is_unset(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _set_token(None)
    calls: list[bool] = []

    def fake_probe(refresh: bool = False) -> Dict[str, Any]:
        calls.append(refresh)
        return _probe_report()

    monkeypatch.setattr(app.state.diagnostics_service, "probe", fake_probe)
    monkeypatch.setattr(
        DiagnosticsService,
        "llm_status",
        staticmethod(lambda *_a, **_k: {"reachability": "reachable"}),
    )

    response = api.get(
        "/api/diagnostics?refresh=true&probe_llm=true",
        headers={"Authorization": "Bearer anything"},
    )

    assert response.status_code == 200
    assert response.json()["method"] == "public_summary"
    assert calls == [False]


def test_evaluate_endpoint_is_rate_limited(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _set_limits(evaluate_per_minute=2)
    app.state.rate_limiter.clear()
    monkeypatch.setattr(app.state, "coordinator", StubCoordinator(), raising=False)
    payload = {"applicant_data": {"AMT_CREDIT": 1000}}

    assert api.post("/api/evaluate", json=payload).status_code == 200
    assert api.post("/api/evaluate", json=payload).status_code == 200
    limited = api.post("/api/evaluate", json=payload)

    assert limited.status_code == 429
    assert limited.headers["Retry-After"].isdigit()
    assert "Rate limit exceeded" in limited.json()["detail"]


def test_rate_limit_buckets_are_independent(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _set_limits(evaluate_per_minute=1, synthetic_per_minute=5)
    app.state.rate_limiter.clear()
    monkeypatch.setattr(app.state, "coordinator", StubCoordinator(), raising=False)

    assert api.post("/api/evaluate", json={"applicant_data": {}}).status_code == 200
    assert api.post("/api/evaluate", json={"applicant_data": {}}).status_code == 429
    synthetic = api.post("/api/synthetic/profile", json={"seed": 1, "risk_bias": 0})
    assert synthetic.status_code == 200
    assert "TARGET" not in synthetic.json()["application"]


def test_diagnostics_endpoint_is_rate_limited(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _set_limits(diagnostics_per_minute=2)
    app.state.rate_limiter.clear()
    monkeypatch.setattr(
        app.state.diagnostics_service, "probe", lambda refresh=False: _probe_report()
    )

    assert api.get("/api/diagnostics").status_code == 200
    assert api.get("/api/diagnostics").status_code == 200
    limited = api.get("/api/diagnostics")

    assert limited.status_code == 429
    assert "diagnostics" in limited.json()["detail"]


def test_every_expensive_route_has_a_rate_limit_dependency() -> None:
    protected_paths = {
        "/api/scenarios/{scenario_id}/evaluate",
        "/api/evaluate",
        "/api/synthetic/profile",
        "/api/synthetic/history",
        "/api/preview/profile",
        "/api/preview/transaction",
        "/api/diagnostics",
        "/api/assistant/explain",
    }
    protected = {
        route.path: route
        for route in app.routes
        if getattr(route, "path", "") in protected_paths
    }

    assert protected.keys() == protected_paths
    for route in protected.values():
        assert route.dependant.dependencies, f"{route.path} is not rate limited"
