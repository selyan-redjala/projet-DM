"""Coordinator tests using deterministic stubs, with no model loading."""

from __future__ import annotations

from typing import Any, Optional

from agents.coordinator import BusinessPolicy, BusinessPolicyConfig, Coordinator


class StubApplicationAgent:
    def __init__(self, status: str = "valid") -> None:
        self.status = status

    def validate(self, record: dict, applicant_id: Optional[int] = None) -> dict:
        return {
            "agent": "application_agent",
            "status": self.status,
            "applicant_id": applicant_id,
            "validated_profile_features": dict(record),
            "validation_errors": [],
            "warnings": [],
        }


class StubProfileAgent:
    def __init__(self, probability: float | None = 0.18) -> None:
        self.probability = probability
        self.calls: list[dict] = []

    def predict(
        self,
        records: Any,
        applicant_id: Optional[int] = None,
        raise_on_missing_model: bool = True,
    ) -> dict:
        self.calls.append({"applicant_id": applicant_id, "records": records})
        return {
            "agent": "profile_agent",
            "status": "predicted" if self.probability is not None else "model_unavailable",
            "applicant_id": applicant_id,
            "default_probability": self.probability,
            "threshold": 0.12,
            "risk_label": "Low risk",
        }


class StubTransactionAgent:
    def __init__(self, probability: float | None = 0.40, has_history: bool = True) -> None:
        self.probability = probability
        self.has_history = has_history
        self.calls: list[dict] = []

    def predict(
        self,
        records: Any,
        applicant_id: Optional[int] = None,
        raise_on_missing_model: bool = True,
    ) -> dict:
        self.calls.append({"applicant_id": applicant_id, "records": records})
        if not self.has_history:
            return {
                "agent": "transaction_agent",
                "status": "no_history",
                "applicant_id": applicant_id,
                "has_history": False,
                "default_probability": None,
                "threshold": 0.62,
                "risk_label": "No credit-card history",
            }
        return {
            "agent": "transaction_agent",
            "status": "predicted" if self.probability is not None else "model_unavailable",
            "applicant_id": applicant_id,
            "has_history": True,
            "default_probability": self.probability,
            "threshold": 0.62,
            "risk_label": "No payment difficulties",
        }


class RaisingTransactionAgent:
    """Simulate a stage failure that still lets the Decision Agent run."""

    def predict(self, records: Any, applicant_id: Optional[int] = None, raise_on_missing_model: bool = True) -> dict:
        raise RuntimeError("GRU unavailable")


class StubDecisionAgent:
    def __init__(self) -> None:
        self.threshold = 0.2
        self.calls: list[dict] = []

    def predict(
        self,
        profile_default_probability: float,
        transaction_default_probability: Optional[float],
        has_transaction_history: bool,
        applicant_id: Optional[int] = None,
        raise_on_missing_model: bool = True,
    ) -> dict:
        self.calls.append(
            {
                "profile_default_probability": profile_default_probability,
                "transaction_default_probability": transaction_default_probability,
                "has_transaction_history": has_transaction_history,
                "applicant_id": applicant_id,
            }
        )
        return {
            "agent": "decision_agent",
            "status": "predicted",
            "applicant_id": applicant_id,
            "default_probability": 0.10,
            "threshold": self.threshold,
            "predicted_class": 0,
            "risk_label": "Low risk",
            "has_transaction_history": has_transaction_history,
        }


class StubExplanationService:
    def explain(self, snapshot: dict, user_prompt=None, enabled: bool = True) -> dict:
        return {
            "status": "stubbed",
            "summary": "stub",
            "recommendation": snapshot["business_recommendation"]["recommendation"],
        }


def _coordinator(
    application_status: str = "valid",
    profile_probability: float | None = 0.18,
    transaction_probability: float | None = 0.4,
    has_history: bool = True,
) -> tuple[Coordinator, StubProfileAgent, StubTransactionAgent, StubDecisionAgent]:
    profile = StubProfileAgent(profile_probability)
    transaction = StubTransactionAgent(transaction_probability, has_history)
    decision = StubDecisionAgent()
    coordinator = Coordinator(
        application_agent=StubApplicationAgent(application_status),  # type: ignore[arg-type]
        profile_agent=profile,  # type: ignore[arg-type]
        transaction_agent=transaction,  # type: ignore[arg-type]
        decision_agent=decision,  # type: ignore[arg-type]
        policy=BusinessPolicy(BusinessPolicyConfig(approve_margin=0.02, reject_margin=0.05)),
        explanation_service=StubExplanationService(),  # type: ignore[arg-type]
    )
    return coordinator, profile, transaction, decision


def test_full_pipeline_maps_transaction_probability_to_decision_agent() -> None:
    coordinator, _, _, decision = _coordinator()

    result = coordinator.evaluate(
        {
            "applicant_id": 100021,
            "applicant_data": {"AMT_CREDIT": 1000},
            "transaction_history": [{"MONTHS_BALANCE": -1}],
        }
    )

    assert result["evaluation_status"] == "completed"
    assert decision.calls[0]["profile_default_probability"] == 0.18
    assert decision.calls[0]["transaction_default_probability"] == 0.4
    assert decision.calls[0]["has_transaction_history"] is True
    assert result["business_recommendation"]["recommendation"] == "approve"


def test_application_alias_is_used_when_applicant_data_is_none() -> None:
    coordinator, _, _, decision = _coordinator()

    result = coordinator.evaluate(
        {
            "applicant_id": 100021,
            "applicant_data": None,
            "application": {"AMT_CREDIT": 1000},
        }
    )

    assert result["evaluation_status"] == "completed"
    assert decision.calls[0]["profile_default_probability"] == 0.18


def test_no_history_passes_none_to_decision_agent() -> None:
    coordinator, _, _, decision = _coordinator(
        transaction_probability=None, has_history=False
    )

    result = coordinator.evaluate(
        {"applicant_id": 100007, "applicant_data": {"AMT_CREDIT": 1000}}
    )

    assert result["transaction_assessment"]["status"] == "no_history"
    assert result["evaluation_status"] == "completed"
    assert decision.calls[0]["transaction_default_probability"] is None
    assert decision.calls[0]["has_transaction_history"] is False


def test_degraded_transaction_agent_is_not_reported_as_completed() -> None:
    coordinator, _, _, decision = _coordinator()
    coordinator.transaction_agent = RaisingTransactionAgent()  # type: ignore[assignment]

    result = coordinator.evaluate(
        {"applicant_id": 1, "applicant_data": {"AMT_CREDIT": 1000}}
    )

    assert result["statuses"]["transaction_agent"] == "agent_error"
    assert result["final_decision"]["status"] == "predicted"
    assert decision.calls
    assert result["evaluation_status"] == "degraded"
    assert any("transaction_agent returned status 'agent_error'" in warning for warning in result["warnings"])
    assert result["business_recommendation"]["recommendation"] == "manual_review"


def test_invalid_application_short_circuits_prediction() -> None:
    coordinator, profile, transaction, decision = _coordinator(application_status="invalid")

    result = coordinator.evaluate({"applicant_id": 1, "applicant_data": {}})

    assert result["final_decision"]["status"] == "not_run"
    assert result["business_recommendation"]["recommendation"] == "manual_review"
    assert profile.calls == []
    assert transaction.calls == []
    assert decision.calls == []


def test_unavailable_transaction_probability_never_reaches_decision_agent() -> None:
    coordinator, _, _, decision = _coordinator(transaction_probability=None, has_history=True)

    result = coordinator.evaluate(
        {"applicant_id": 1, "applicant_data": {}, "transaction_history": [{"x": 1}]}
    )

    assert result["transaction_assessment"]["status"] == "model_unavailable"
    assert result["final_decision"]["status"] == "not_run"
    assert decision.calls == []
    assert result["business_recommendation"]["recommendation"] == "manual_review"


def test_explanation_recommendation_matches_policy() -> None:
    coordinator, _, _, _ = _coordinator()

    result = coordinator.evaluate({"applicant_id": 1, "applicant_data": {}})

    assert result["explanation"]["recommendation"] == result["business_recommendation"]["recommendation"]
