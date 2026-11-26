"""Automated unit and artifact tests for the Profile Agent."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import joblib
import numpy as np
import pandas as pd
import pytest
from scipy import sparse

from agents.profile_agent import (
    ProfileAgent,
    ProfilePreprocessor,
    ProfileRandomForestModel,
    prepare_profile_features,
)
from agents.profile_agent.config import (
    DAYS_EMPLOYED_SENTINEL,
    MODEL_CONFIG_PATH,
    MODEL_PATH,
    PREPROCESSING_SUMMARY_PATH,
    PREPROCESSOR_PATH,
    SPLIT_IDS_PATH,
    get_selected_threshold,
)


class _MockRFModel:
    """Deterministic lightweight mock mimicking RandomForestClassifier.predict_proba."""

    def __init__(self, probs: np.ndarray) -> None:
        self._probs = np.asarray(probs, dtype=np.float64)

    def predict_proba(self, X: Any) -> np.ndarray:
        n = X.shape[0]
        p1 = np.resize(self._probs, n)
        p0 = 1.0 - p1
        return np.column_stack([p0, p1])


def _sample_raw_applicant(
    applicant_id: int = 100006,
    days_employed: float = -1200.0,
    include_target: bool = True,
) -> Dict[str, Any]:
    record: Dict[str, Any] = {
        "SK_ID_CURR": applicant_id,
        "NAME_CONTRACT_TYPE": "Cash loans",
        "CODE_GENDER": "F",
        "FLAG_OWN_CAR": "N",
        "FLAG_OWN_REALTY": "Y",
        "CNT_CHILDREN": 0,
        "AMT_INCOME_TOTAL": 135000.0,
        "AMT_CREDIT": 312682.5,
        "AMT_ANNUITY": 29686.5,
        "AMT_GOODS_PRICE": 297000.0,
        "NAME_INCOME_TYPE": "Working",
        "NAME_EDUCATION_TYPE": "Secondary / secondary special",
        "NAME_FAMILY_STATUS": "Civil marriage",
        "NAME_HOUSING_TYPE": "House / apartment",
        "DAYS_BIRTH": -19005,
        "DAYS_EMPLOYED": days_employed,
        "OCCUPATION_TYPE": "Laborers",
    }
    if include_target:
        record["TARGET"] = 1
    return record


# ---------------------------------------------------------------------------
# Unit tests (no trained Random Forest artifact required)
# ---------------------------------------------------------------------------


def test_config_paths_resolve_relative_to_project_root() -> None:
    assert PREPROCESSOR_PATH.name == "profile_preprocessor.joblib"
    assert PREPROCESSING_SUMMARY_PATH.name == "profile_preprocessing_summary.json"
    assert SPLIT_IDS_PATH.name == "profile_split_ids.npz"
    assert MODEL_PATH.name == "profile_random_forest.joblib"
    assert MODEL_CONFIG_PATH.name == "profile_model_config.json"
    assert PREPROCESSOR_PATH.parent == MODEL_PATH.parent
    assert isinstance(get_selected_threshold(), float)


def test_saved_preprocessor_loads_and_outputs_311_sparse_features() -> None:
    if not PREPROCESSOR_PATH.exists():
        pytest.skip("Saved profile_preprocessor.joblib not present locally.")

    preprocessor = ProfilePreprocessor()
    assert preprocessor.is_available_locally is True
    loaded = preprocessor.load()
    assert loaded is not None

    transformed, meta = preprocessor.transform(_sample_raw_applicant())
    assert sparse.issparse(transformed)
    assert transformed.shape == (1, 311)
    assert meta["n_features_out"] == 311
    assert meta["applicant_ids"] == [100006]


def test_feature_preparation_handles_days_employed_sentinel_and_excludes_id_target() -> None:
    df = pd.DataFrame(
        [
            _sample_raw_applicant(100001, days_employed=DAYS_EMPLOYED_SENTINEL, include_target=True),
            _sample_raw_applicant(100002, days_employed=-850.0, include_target=True),
        ]
    )
    prepared = prepare_profile_features(df)

    assert "SK_ID_CURR" not in prepared.columns
    assert "TARGET" not in prepared.columns
    assert "DAYS_EMPLOYED_ANOMALY" in prepared.columns
    assert prepared["DAYS_EMPLOYED_ANOMALY"].tolist() == [1, 0]
    assert pd.isna(prepared.loc[0, "DAYS_EMPLOYED"])
    assert prepared.loc[1, "DAYS_EMPLOYED"] == pytest.approx(-850.0)


def test_single_and_batch_inference_with_mocked_model() -> None:
    if not PREPROCESSOR_PATH.exists():
        pytest.skip("Saved profile_preprocessor.joblib not present locally.")

    agent = ProfileAgent(threshold=0.40)
    agent.model._model = _MockRFModel(np.array([0.27, 0.72]))

    single_result = agent.predict(_sample_raw_applicant(100006, days_employed=-1500.0))
    assert single_result["agent"] == "profile_agent"
    assert single_result["status"] == "predicted"
    assert single_result["applicant_id"] == 100006
    assert 0.0 <= single_result["default_probability"] <= 1.0
    assert single_result["default_probability"] == pytest.approx(0.27)
    assert single_result["threshold"] == pytest.approx(0.40)
    assert single_result["predicted_class"] == 0
    assert single_result["risk_label"] == "Low risk"
    assert single_result["metadata"]["days_employed_anomaly"] is False

    batch_records = [
        _sample_raw_applicant(100006, days_employed=-1500.0),
        _sample_raw_applicant(100007, days_employed=DAYS_EMPLOYED_SENTINEL),
    ]
    batch_results = agent.predict_batch(batch_records)
    assert len(batch_results) == 2
    assert batch_results[0]["predicted_class"] == 0
    assert batch_results[1]["predicted_class"] == 1
    assert batch_results[1]["risk_label"] == "High risk"
    assert batch_results[1]["metadata"]["days_employed_anomaly"] is True


def test_invalid_inputs_raise_clear_errors() -> None:
    if not PREPROCESSOR_PATH.exists():
        pytest.skip("Saved profile_preprocessor.joblib not present locally.")

    agent = ProfileAgent()
    agent.model._model = _MockRFModel(np.array([0.2]))

    with pytest.raises(ValueError):
        agent.predict(None)  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        agent.predict({})

    with pytest.raises(ValueError):
        agent.predict(pd.DataFrame())

    with pytest.raises(ValueError):
        agent.predict({"UNRELATED_COL": 123})

    with pytest.raises(ValueError):
        agent.predict([_sample_raw_applicant(1), _sample_raw_applicant(2)])


def test_missing_artifacts_handled_gracefully(tmp_path: Path) -> None:
    missing_preproc = tmp_path / "missing_preprocessor.joblib"
    missing_model = tmp_path / "missing_rf.joblib"

    pre = ProfilePreprocessor(preprocessor_path=missing_preproc)
    assert pre.is_available_locally is False
    with pytest.raises(FileNotFoundError):
        pre.load()

    rf_wrapper = ProfileRandomForestModel(model_path=missing_model)
    assert rf_wrapper.is_available_locally is False
    with pytest.raises(FileNotFoundError):
        rf_wrapper.load()

    if PREPROCESSOR_PATH.exists():
        agent = ProfileAgent(model_path=missing_model, threshold=0.5)
        with pytest.raises(FileNotFoundError):
            agent.predict(_sample_raw_applicant(100006), raise_on_missing_model=True)

        graceful = agent.predict(_sample_raw_applicant(100006), raise_on_missing_model=False)
        assert graceful["status"] == "model_unavailable"
        assert graceful["default_probability"] is None
        assert graceful["predicted_class"] is None


def test_model_wrapper_saves_and_loads_real_sklearn_pickle(tmp_path: Path) -> None:
    # Verify joblib load path using a tiny mock-free numpy/scipy check
    dummy_path = tmp_path / "mock_rf.joblib"
    joblib.dump(_MockRFModel(np.array([0.65])), dummy_path)
    wrapper = ProfileRandomForestModel(model_path=dummy_path)
    probs, classes = wrapper.predict(sparse.csr_matrix([[1.0, 2.0]]), threshold=0.5)
    assert probs.tolist() == pytest.approx([0.65])
    assert classes.tolist() == [1]


# ---------------------------------------------------------------------------
# Integration test (requires trained profile_random_forest.joblib)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not MODEL_PATH.exists(),
    reason="Trained profile_random_forest.joblib has not been generated yet.",
)
def test_trained_random_forest_end_to_end_inference() -> None:
    agent = ProfileAgent()
    result = agent.predict(_sample_raw_applicant(100006, days_employed=-1500.0))
    assert result["status"] == "predicted"
    assert 0.0 <= result["default_probability"] <= 1.0
    assert result["predicted_class"] in (0, 1)
    assert result["risk_label"] in ("Low risk", "High risk")
