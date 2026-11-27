"""Dedicated unit tests for Decision Agent inference.

These tests use a lightweight fake pipeline and temporary placeholder artifacts.
They never load or retrain the real Decision Agent model.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from agents.decision_agent.agent import DecisionAgent
from agents.decision_agent.config import DECISION_FEATURES
from agents.decision_agent.model import DecisionLogisticModel


class _FakePipeline:
    """Minimal sklearn-like binary classifier for inference tests."""

    def __init__(self, default_probabilities) -> None:
        self._default_probabilities = np.asarray(
            default_probabilities, dtype=np.float64
        )
        self.calls = []

    def predict_proba(self, features: np.ndarray) -> np.ndarray:
        arr = np.asarray(features, dtype=np.float64)
        self.calls.append(arr.copy())
        probs = self._default_probabilities
        if probs.size != arr.shape[0]:
            raise AssertionError(
                f"Fake pipeline expected {probs.size} rows, got {arr.shape[0]}."
            )
        return np.column_stack([1.0 - probs, probs])


def _make_agent(tmp_path, default_probabilities=(0.25,), threshold=0.5):
    """Create a DecisionAgent backed by a fake in-memory pipeline."""
    pipeline_path = tmp_path / "decision_agent_pipeline.joblib"
    pipeline_path.write_bytes(b"placeholder")  # presence check only; never loaded

    agent = DecisionAgent(
        pipeline_path=pipeline_path,
        config_path=tmp_path / "decision_agent_config.json",
        validation_metrics_path=tmp_path / "decision_validation_metrics.json",
        test_metrics_path=tmp_path / "decision_test_metrics.json",
        threshold=threshold,
    )
    fake_pipeline = _FakePipeline(default_probabilities)
    agent.model._pipeline = fake_pipeline
    return agent, fake_pipeline


# ---------------------------------------------------------------------------
# Valid inputs
# ---------------------------------------------------------------------------


def test_valid_applicant_with_transaction_history(tmp_path) -> None:
    agent, fake = _make_agent(tmp_path, [0.42])

    result = agent.predict(
        profile_default_probability=0.1,
        transaction_default_probability=0.2,
        has_transaction_history=True,
        applicant_id=7,
    )

    assert result["status"] == "predicted"
    assert result["applicant_id"] == 7
    assert result["default_probability"] == pytest.approx(0.42)
    assert result["predicted_class"] == 0
    assert result["threshold"] == pytest.approx(0.5)
    assert result["has_transaction_history"] is True
    assert result["metadata"]["profile_default_probability"] == pytest.approx(0.1)
    assert result["metadata"]["transaction_default_probability"] == pytest.approx(0.2)

    assert fake.calls[0].shape == (1, 3)
    np.testing.assert_allclose(fake.calls[0][0], [0.1, 0.2, 1.0])


@pytest.mark.parametrize("tx_value", [None, float("nan"), np.nan, np.float32("nan")])
def test_valid_applicant_without_transaction_history(tmp_path, tx_value) -> None:
    agent, fake = _make_agent(tmp_path, [0.15])

    result = agent.predict(
        profile_default_probability=0.1,
        transaction_default_probability=tx_value,
        has_transaction_history=False,
    )

    assert result["status"] == "predicted"
    assert result["metadata"]["transaction_default_probability"] is None
    assert fake.calls[0].shape == (1, 3)
    assert fake.calls[0][0, 0] == pytest.approx(0.1)
    assert np.isnan(fake.calls[0][0, 1])
    assert fake.calls[0][0, 2] == 0.0


# ---------------------------------------------------------------------------
# Invalid history indicators
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_history", [2, -1, 3, np.int64(2), 0.0, 1.0, "1"])
def test_invalid_history_indicators(tmp_path, bad_history) -> None:
    agent, _ = _make_agent(tmp_path)

    result = agent.predict(
        profile_default_probability=0.1,
        transaction_default_probability=None,
        has_transaction_history=bad_history,
    )

    assert result["status"] == "invalid_input"
    assert "has_transaction_history" in result["error"]


# ---------------------------------------------------------------------------
# Invalid probabilities
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_profile", [-0.1, 1.1, float("nan"), float("inf"), float("-inf")]
)
def test_invalid_profile_probabilities(tmp_path, bad_profile) -> None:
    agent, _ = _make_agent(tmp_path)

    result = agent.predict(
        profile_default_probability=bad_profile,
        transaction_default_probability=None,
        has_transaction_history=False,
    )

    assert result["status"] == "invalid_input"
    assert "profile_default_probability" in result["error"]


@pytest.mark.parametrize(
    "bad_tx", [-0.1, 1.1, float("nan"), np.float32("nan"), float("inf")]
)
def test_invalid_transaction_probability_with_history(tmp_path, bad_tx) -> None:
    agent, _ = _make_agent(tmp_path)

    result = agent.predict(
        profile_default_probability=0.1,
        transaction_default_probability=bad_tx,
        has_transaction_history=True,
    )

    assert result["status"] == "invalid_input"
    assert "transaction_default_probability" in result["error"]


@pytest.mark.parametrize("bad_tx", [0.0, 0.5, 1.0, "nan", float("inf")])
def test_invalid_transaction_probability_without_history(tmp_path, bad_tx) -> None:
    agent, _ = _make_agent(tmp_path)

    result = agent.predict(
        profile_default_probability=0.1,
        transaction_default_probability=bad_tx,
        has_transaction_history=False,
    )

    assert result["status"] == "invalid_input"
    assert "transaction_default_probability" in result["error"]


# ---------------------------------------------------------------------------
# Batch behavior
# ---------------------------------------------------------------------------


def test_batch_mixed_valid_and_invalid_preserves_order(tmp_path) -> None:
    agent, fake = _make_agent(tmp_path, [0.2, 0.9])
    records = [
        {
            "applicant_id": 1,
            "profile_default_probability": 0.1,
            "transaction_default_probability": 0.2,
            "has_transaction_history": True,
        },
        {
            "applicant_id": 2,
            "profile_default_probability": 0.1,
            "transaction_default_probability": None,
            "has_transaction_history": 2,
        },
        {
            "applicant_id": 3,
            "profile_default_probability": 0.3,
            "transaction_default_probability": None,
            "has_transaction_history": False,
        },
        {
            "applicant_id": 4,
            "profile_default_probability": float("nan"),
            "transaction_default_probability": None,
            "has_transaction_history": False,
        },
    ]

    results = agent.predict_batch(records)

    assert [result["applicant_id"] for result in results] == [1, 2, 3, 4]
    assert [result["status"] for result in results] == [
        "predicted",
        "invalid_input",
        "predicted",
        "invalid_input",
    ]
    assert results[0]["default_probability"] == pytest.approx(0.2)
    assert results[2]["default_probability"] == pytest.approx(0.9)
    assert fake.calls[0].shape == (2, 3)
    np.testing.assert_allclose(fake.calls[0][0], [0.1, 0.2, 1.0])
    assert np.isnan(fake.calls[0][1, 1])
    assert fake.calls[0][1, 2] == 0.0


def test_batch_all_invalid_returns_invalid_results_without_error(tmp_path) -> None:
    agent, fake = _make_agent(tmp_path, [])
    records = [
        {
            "applicant_id": 1,
            "profile_default_probability": 0.1,
            "transaction_default_probability": None,
            "has_transaction_history": 2,
        },
        {
            "applicant_id": 2,
            "profile_default_probability": float("nan"),
            "transaction_default_probability": None,
            "has_transaction_history": False,
        },
    ]

    results = agent.predict_batch(records)

    assert len(results) == 2
    assert [result["applicant_id"] for result in results] == [1, 2]
    assert [result["status"] for result in results] == [
        "invalid_input",
        "invalid_input",
    ]
    assert all(result["default_probability"] is None for result in results)
    assert fake.calls == []


def test_empty_batch_returns_empty_list(tmp_path) -> None:
    agent, fake = _make_agent(tmp_path)

    assert agent.predict_batch([]) == []
    assert fake.calls == []


# ---------------------------------------------------------------------------
# Threshold validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("bad_threshold", "expected_error"),
    [
        (-0.1, ValueError),
        (1.1, ValueError),
        (float("nan"), ValueError),
        (float("inf"), ValueError),
        ("abc", TypeError),
    ],
)
def test_invalid_threshold_rejected(
    tmp_path, bad_threshold, expected_error
) -> None:
    agent, _ = _make_agent(tmp_path)

    with pytest.raises(expected_error, match="threshold"):
        agent.predict(
            profile_default_probability=0.1,
            transaction_default_probability=None,
            has_transaction_history=False,
            threshold=bad_threshold,
        )


def test_invalid_constructor_threshold_rejected(tmp_path) -> None:
    with pytest.raises(ValueError, match="threshold"):
        DecisionAgent(
            pipeline_path=tmp_path / "missing.joblib",
            config_path=tmp_path / "missing.json",
            validation_metrics_path=tmp_path / "missing_val.json",
            test_metrics_path=tmp_path / "missing_test.json",
            threshold=1.5,
        )


def test_model_predict_rejects_invalid_threshold(tmp_path) -> None:
    model = DecisionLogisticModel(pipeline_path=tmp_path / "missing.joblib")

    for bad_threshold in (-0.1, 1.1, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="threshold"):
            model.predict(np.zeros((1, 3)), threshold=bad_threshold)

    with pytest.raises(TypeError, match="threshold"):
        model.predict(np.zeros((1, 3)), threshold="abc")


# ---------------------------------------------------------------------------
# Model feature contract
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "features",
    [
        np.zeros((2, 2)),
        np.zeros((2, 4)),
        np.zeros(2),
        np.zeros(4),
    ],
)
def test_model_rejects_incorrect_feature_count(features) -> None:
    with pytest.raises(ValueError, match="exactly 3 features"):
        DecisionLogisticModel._validate_features(features)


def test_model_rejects_non_2d_features() -> None:
    with pytest.raises(ValueError, match="2D feature matrix"):
        DecisionLogisticModel._validate_features(np.zeros((2, 3, 1)))


def test_model_accepts_correct_feature_count_and_order() -> None:
    features = np.zeros((2, 3))
    arr = DecisionLogisticModel._validate_features(features)
    assert arr.shape == (2, 3)

    frame = pd.DataFrame(
        [[0.1, 0.2, 1.0]],
        columns=DECISION_FEATURES,
    )
    frame_arr = DecisionLogisticModel._validate_features(frame)
    assert frame_arr.shape == (1, 3)


def test_model_rejects_dataframe_with_wrong_feature_order() -> None:
    frame = pd.DataFrame(
        [[0.1, 0.2, 1.0]],
        columns=[
            "transaction_default_probability",
            "profile_default_probability",
            "has_transaction_history",
        ],
    )

    with pytest.raises(ValueError, match="feature columns"):
        DecisionLogisticModel._validate_features(frame)


def test_model_predict_uses_validated_threshold(tmp_path) -> None:
    model = DecisionLogisticModel(pipeline_path=tmp_path / "missing.joblib")
    model._pipeline = _FakePipeline([0.4, 0.7])

    probs, classes = model.predict(np.zeros((2, 3)), threshold=0.5)

    np.testing.assert_allclose(probs, [0.4, 0.7])
    np.testing.assert_array_equal(classes, [0, 1])


# ---------------------------------------------------------------------------
# Model-unavailable behavior
# ---------------------------------------------------------------------------


def _make_unavailable_agent(tmp_path) -> DecisionAgent:
    return DecisionAgent(
        pipeline_path=tmp_path / "missing_pipeline.joblib",
        config_path=tmp_path / "missing_config.json",
        validation_metrics_path=tmp_path / "missing_val.json",
        test_metrics_path=tmp_path / "missing_test.json",
        threshold=0.5,
    )


def test_model_unavailable_raises_by_default(tmp_path) -> None:
    agent = _make_unavailable_agent(tmp_path)

    with pytest.raises(FileNotFoundError):
        agent.predict(
            profile_default_probability=0.1,
            transaction_default_probability=None,
            has_transaction_history=False,
        )


def test_model_unavailable_returns_results_when_not_raising(tmp_path) -> None:
    agent = _make_unavailable_agent(tmp_path)
    records = [
        {
            "applicant_id": 1,
            "profile_default_probability": 0.1,
            "transaction_default_probability": 0.2,
            "has_transaction_history": True,
        },
        {
            "applicant_id": 2,
            "profile_default_probability": 0.3,
            "transaction_default_probability": None,
            "has_transaction_history": False,
        },
    ]

    results = agent.predict_batch(records, raise_on_missing_model=False)

    assert [result["applicant_id"] for result in results] == [1, 2]
    assert all(result["status"] == "model_unavailable" for result in results)
    assert all(result["default_probability"] is None for result in results)
    assert all(result["predicted_class"] is None for result in results)


def test_model_unavailable_takes_precedence_over_invalid_input(tmp_path) -> None:
    """Existing behavior: availability is checked before input validation."""
    agent = _make_unavailable_agent(tmp_path)
    records = [
        {
            "applicant_id": 1,
            "profile_default_probability": 0.1,
            "transaction_default_probability": None,
            "has_transaction_history": 2,
        }
    ]

    results = agent.predict_batch(records, raise_on_missing_model=False)

    assert results[0]["status"] == "model_unavailable"
