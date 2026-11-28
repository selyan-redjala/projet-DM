"""Regression tests for public assistant response redaction."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any, Dict, Iterator

import pytest
from fastapi.testclient import TestClient

from backend.app import app
from backend.security import InMemoryRateLimiter
from src.common.llm_base import BaseLLMService, LLMRequest, LLMResponse

_GENERIC_FAILURE_MESSAGE = (
    "Explanation provider is unavailable; showing a deterministic summary."
)
_EXPECTED_KEYS = {
    "status",
    "source",
    "summary",
    "observations",
    "caveats",
    "recommendation",
    "provider",
    "model",
    "message",
}
_SECRET_MARKERS = (
    "secret-provider",
    "secret-model",
    "http://secret-host.internal",
    "SECRET_TOKEN",
    "provider internal note",
    "prepared_prompt",
)


class StaticLLM(BaseLLMService):
    """Configured provider stub with deliberately sensitive metadata."""

    def __init__(self, response: LLMResponse) -> None:
        self._response = response

    @property
    def is_configured(self) -> bool:
        return True

    def generate(self, request: LLMRequest) -> LLMResponse:
        return self._response


class RaisingLLM(BaseLLMService):
    """Configured provider stub that raises a secret-bearing exception."""

    @property
    def is_configured(self) -> bool:
        return True

    def generate(self, request: LLMRequest) -> LLMResponse:
        raise RuntimeError(
            "POST http://secret-host.internal/api/generate failed "
            "with SECRET_TOKEN: RuntimeError detail"
        )


@pytest.fixture
def api() -> Iterator[TestClient]:
    original_limiter = app.state.rate_limiter
    original_llm = getattr(app.state, "llm_service", None)
    app.state.rate_limiter = InMemoryRateLimiter()
    yield TestClient(app)
    app.state.rate_limiter = original_limiter
    if original_llm is None:
        try:
            del app.state.llm_service
        except (AttributeError, KeyError):
            pass
    else:
        app.state.llm_service = original_llm


def _snapshot() -> Dict[str, Any]:
    return {
        "applicant_id": 100021,
        "application_validation": {"status": "valid"},
        "profile_assessment": {
            "status": "predicted",
            "default_probability": 0.18,
            "threshold": 0.12,
            "risk_label": "Low risk",
        },
        "transaction_assessment": {"status": "no_history"},
        "final_decision": {
            "status": "predicted",
            "default_probability": 0.19,
            "threshold": 0.126,
            "predicted_class": 0,
            "risk_label": "Low risk",
        },
        "business_recommendation": {"recommendation": "approve"},
    }


def _post(
    api: TestClient, llm: Any, *, enabled: bool = True
) -> Dict[str, Any]:
    app.state.llm_service = llm
    response = api.post(
        "/api/assistant/explain",
        json={
            "snapshot": _snapshot(),
            "explanation_enabled": enabled,
        },
    )
    assert response.status_code == 200
    return response.json()


def _assert_public_contract(body: Dict[str, Any]) -> None:
    assert set(body) == _EXPECTED_KEYS
    assert body["provider"] is None
    assert body["model"] is None
    assert "base_url" not in body
    assert "available_models" not in body
    encoded = json.dumps(body)
    for marker in _SECRET_MARKERS:
        assert marker not in encoded


def test_successful_configured_provider_keeps_explanation_but_drops_provider_identity(
    api: TestClient,
) -> None:
    generated = {
        "summary": "The frozen outputs support the educational recommendation.",
        "observations": ["Profile probability is 18.00%."],
        "caveats": ["Educational policy only."],
        "recommendation": "reject",
    }
    llm = StaticLLM(
        LLMResponse(
            status="success",
            text=json.dumps(generated),
            provider="secret-provider",
            model="secret-model",
            message="provider internal note http://secret-host.internal",
        )
    )

    body = _post(api, llm)

    assert body["status"] == "generated"
    assert body["source"] == "language_model"
    assert body["summary"] == generated["summary"]
    assert body["observations"] == generated["observations"]
    assert body["caveats"] == generated["caveats"]
    assert body["recommendation"] == "approve"
    assert body["message"] is None
    _assert_public_contract(body)


def test_provider_failure_message_with_secret_url_and_token_is_redacted(
    api: TestClient,
) -> None:
    llm = StaticLLM(
        LLMResponse(
            status="unavailable",
            text=None,
            provider="secret-provider",
            model="secret-model",
            message=(
                "POST http://secret-host.internal/api/generate failed "
                "with SECRET_TOKEN"
            ),
        )
    )

    body = _post(api, llm)

    assert body["status"] == "unavailable"
    assert body["source"] == "deterministic_fallback"
    assert body["summary"]
    assert body["recommendation"] == "approve"
    assert body["message"] == _GENERIC_FAILURE_MESSAGE
    _assert_public_contract(body)


def test_provider_exception_details_are_not_returned(api: TestClient) -> None:
    body = _post(api, RaisingLLM())

    assert body["status"] == "unavailable"
    assert body["source"] == "deterministic_fallback"
    assert body["message"] == _GENERIC_FAILURE_MESSAGE
    _assert_public_contract(body)


def test_invalid_provider_response_does_not_expose_internal_details(
    api: TestClient,
) -> None:
    llm = StaticLLM(
        LLMResponse(
            status="success",
            text="not JSON",
            provider="secret-provider",
            model="secret-model",
            message="internal endpoint http://secret-host.internal",
        )
    )

    body = _post(api, llm)

    assert body["status"] == "malformed_response"
    assert body["source"] == "deterministic_fallback"
    assert body["message"] == _GENERIC_FAILURE_MESSAGE
    _assert_public_contract(body)


def test_unconfigured_provider_uses_deterministic_fallback_without_provider_details(
    api: TestClient,
) -> None:
    body = _post(
        api,
        SimpleNamespace(
            is_configured=False,
            model="secret-model",
            base_url="http://secret-host.internal",
        ),
    )

    assert body["status"] == "not_configured"
    assert body["source"] == "deterministic_fallback"
    assert body["message"] == (
        "No explanation provider is configured; using deterministic summary."
    )
    assert body["recommendation"] == "approve"
    _assert_public_contract(body)


def test_disabled_explanation_keeps_fixed_safe_message(api: TestClient) -> None:
    llm = StaticLLM(
        LLMResponse(
            status="success",
            text="{}",
            provider="secret-provider",
            model="secret-model",
            message="provider internal note",
        )
    )

    body = _post(api, llm, enabled=False)

    assert body["status"] == "disabled"
    assert body["source"] == "deterministic_fallback"
    assert body["message"] == "Explanation was disabled by the request."
    _assert_public_contract(body)
