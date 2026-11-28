"""Tests for the educational business policy."""

from __future__ import annotations

import pytest

from agents.coordinator.policy import BusinessPolicy, BusinessPolicyConfig


def _decision(probability: float | None, threshold: float = 0.2) -> dict:
    return {
        "status": "predicted" if probability is not None else "model_unavailable",
        "default_probability": probability,
        "threshold": threshold,
    }


def test_probability_below_approval_boundary_approves() -> None:
    policy = BusinessPolicy(BusinessPolicyConfig(approve_margin=0.02, reject_margin=0.05))

    result = policy.decide(_decision(0.10))

    assert result["recommendation"] == "approve"
    assert result["thresholds"]["approve_at_or_below"] == pytest.approx(0.18)
    assert result["educational_only"] is True


def test_probability_above_rejection_boundary_rejects() -> None:
    policy = BusinessPolicy(BusinessPolicyConfig(approve_margin=0.02, reject_margin=0.05))

    result = policy.decide(_decision(0.30))

    assert result["recommendation"] == "reject"


def test_middle_band_goes_to_manual_review() -> None:
    policy = BusinessPolicy(BusinessPolicyConfig(approve_margin=0.02, reject_margin=0.05))

    result = policy.decide(_decision(0.22))

    assert result["recommendation"] == "manual_review"


def test_unavailable_probability_goes_to_manual_review() -> None:
    policy = BusinessPolicy()

    result = policy.decide(_decision(None))

    assert result["recommendation"] == "manual_review"
    assert "no usable probability" in result["reason"]


def test_policy_does_not_modify_model_probability() -> None:
    policy = BusinessPolicy()

    result = policy.decide(_decision(0.11))

    assert result["model_probability_unchanged"] is True


def test_degraded_upstream_stage_forces_manual_review_by_default() -> None:
    policy = BusinessPolicy(BusinessPolicyConfig(approve_margin=0.02, reject_margin=0.05))

    result = policy.decide(
        _decision(0.10),
        upstream_statuses={"transaction_agent": "agent_error"},
    )

    assert result["recommendation"] == "manual_review"
    assert "transaction_agent status is 'agent_error'" in result["reason"]
    assert result["manual_review_on_unavailable"] is True


def test_opt_out_records_degraded_stage_but_keeps_frozen_probability_rule() -> None:
    policy = BusinessPolicy(
        BusinessPolicyConfig(
            approve_margin=0.02,
            reject_margin=0.05,
            manual_review_on_unavailable=False,
        )
    )

    result = policy.decide(
        _decision(0.10),
        upstream_statuses={"transaction_agent": "agent_error"},
    )

    assert result["recommendation"] == "approve"
    assert "transaction_agent status is 'agent_error'" in result["reason"]
    assert result["manual_review_on_unavailable"] is False


def test_opt_out_cannot_override_a_missing_final_probability() -> None:
    policy = BusinessPolicy(
        BusinessPolicyConfig(manual_review_on_unavailable=False)
    )

    result = policy.decide(_decision(None))

    assert result["recommendation"] == "manual_review"
    assert "no usable probability" in result["reason"]


def test_unavailable_override_is_parsed_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("POLICY_MANUAL_REVIEW_ON_UNAVAILABLE", "false")
    assert BusinessPolicyConfig.from_env().manual_review_on_unavailable is False

    monkeypatch.setenv("POLICY_MANUAL_REVIEW_ON_UNAVAILABLE", "true")
    assert BusinessPolicyConfig.from_env().manual_review_on_unavailable is True
