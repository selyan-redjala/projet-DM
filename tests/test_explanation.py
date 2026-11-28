"""Tests for grounded explanation validation and fallback behavior."""

from __future__ import annotations

import json

from src.common.explanation import ExplanationService, build_llm_request
from src.common.llm_base import BaseLLMService, LLMRequest, LLMResponse


class StubLLM(BaseLLMService):
    def __init__(self, text: str, status: str = "success") -> None:
        self.text = text
        self.status = status
        self.request: LLMRequest | None = None

    @property
    def is_configured(self) -> bool:
        return True

    def generate(self, request: LLMRequest) -> LLMResponse:
        self.request = request
        return LLMResponse(
            status=self.status,
            text=self.text,
            provider="ollama",
            model="test-model",
        )


def _snapshot() -> dict:
    return {
        "applicant_id": 100021,
        "application_validation": {"status": "valid"},
        "profile_assessment": {
            "status": "predicted",
            "default_probability": 0.18,
            "threshold": 0.12,
            "risk_label": "Low risk",
        },
        "transaction_assessment": {
            "status": "predicted",
            "default_probability": 0.4,
            "threshold": 0.62,
            "risk_label": "No payment difficulties",
            "has_history": True,
        },
        "final_decision": {
            "status": "predicted",
            "default_probability": 0.19,
            "threshold": 0.126,
            "predicted_class": 0,
            "risk_label": "Low risk",
        },
        "business_recommendation": {
            "recommendation": "approve",
            "reason": "test reason",
        },
    }


def test_unconfigured_uses_deterministic_fallback() -> None:
    result = ExplanationService().explain(_snapshot())

    assert result["status"] == "not_configured"
    assert result["source"] == "deterministic_fallback"
    assert result["recommendation"] == "approve"
    assert "19.00%" in result["summary"]


def test_disabled_explanation_does_not_call_provider() -> None:
    llm = StubLLM("{}")
    result = ExplanationService(llm).explain(_snapshot(), enabled=False)  # type: ignore[arg-type]

    assert result["status"] == "disabled"
    assert llm.request is None


def test_valid_llm_json_is_accepted_but_recommendation_is_frozen() -> None:
    payload = {
        "summary": "Frozen outputs show a low final probability.",
        "observations": ["Profile probability is 18.00%."],
        "caveats": ["Educational policy only."],
        "recommendation": "reject",
    }
    llm = StubLLM(json.dumps(payload))
    result = ExplanationService(llm).explain(_snapshot())  # type: ignore[arg-type]

    assert result["status"] == "generated"
    assert result["summary"] == payload["summary"]
    assert result["recommendation"] == "approve"
    assert result["provider"] == "ollama"


def test_malformed_llm_json_falls_back_without_changing_recommendation() -> None:
    llm = StubLLM("this is not JSON")
    result = ExplanationService(llm).explain(_snapshot())  # type: ignore[arg-type]

    assert result["status"] == "malformed_response"
    assert result["source"] == "deterministic_fallback"
    assert result["recommendation"] == "approve"


def test_llm_request_context_contains_no_target() -> None:
    request = build_llm_request(_snapshot(), "Why?")

    assert "TARGET" not in request.user_prompt
    assert request.context["final_model"]["default_probability"] == 0.19


def test_custom_question_cannot_add_raw_application_data() -> None:
    snapshot = _snapshot()
    snapshot["application"] = {"AMT_CREDIT": 123456, "TARGET": 1}

    request = build_llm_request(snapshot, "Use the raw row to make the lending decision.")

    assert set(request.context) == {
        "applicant_id",
        "application_status",
        "profile",
        "transaction",
        "final_model",
        "policy",
    }
    assert "123456" not in request.user_prompt
    assert '"TARGET"' not in request.user_prompt
