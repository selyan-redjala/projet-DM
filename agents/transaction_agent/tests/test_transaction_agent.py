"""Unit and integration tests for the Transaction Agent."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

from agents.transaction_agent import (
    TransactionAgent,
    TransactionGRUModel,
    TransactionPreprocessor,
)
from agents.transaction_agent.config import (
    DEFAULT_THRESHOLD,
    PADDING_VALUE,
    PREPROCESSING_CONFIG_PATH,
    SCALER_PATH,
    SPLIT_IDS_PATH,
)
from agents.transaction_agent.llm import TransactionLLMService
from src.common.config import PROCESSED_DATA_DIR


def _sample_monthly_row(
    applicant_id: int = 999001,
    months_balance: int = -1,
    amt_balance: float = 10000.0,
    amt_drawings_current: float = 1000.0,
    amt_payment_current: float = 2000.0,
    amt_inst_min: float | None = 500.0,
    cnt_inst_mature: float | None = 5.0,
    sk_dpd: int = 0,
    status_active: int = 1,
) -> dict:
    return {
        "SK_ID_CURR": applicant_id,
        "MONTHS_BALANCE": months_balance,
        "AMT_BALANCE": amt_balance,
        "AMT_CREDIT_LIMIT_ACTUAL": 100000,
        "AMT_RECEIVABLE_PRINCIPAL": amt_balance * 0.95,
        "AMT_DRAWINGS_CURRENT": amt_drawings_current,
        "AMT_DRAWINGS_ATM_CURRENT": 0.0,
        "AMT_DRAWINGS_OTHER_CURRENT": 0.0,
        "AMT_DRAWINGS_POS_CURRENT": amt_drawings_current,
        "AMT_PAYMENT_CURRENT": amt_payment_current,
        "AMT_PAYMENT_TOTAL_CURRENT": amt_payment_current,
        "CNT_DRAWINGS_CURRENT": 2,
        "CNT_DRAWINGS_ATM_CURRENT": 0,
        "CNT_DRAWINGS_OTHER_CURRENT": 0,
        "CNT_DRAWINGS_POS_CURRENT": 2,
        "AMT_INST_MIN_REGULARITY": amt_inst_min,
        "CNT_INSTALMENT_MATURE_CUM": cnt_inst_mature,
        "SK_DPD": sk_dpd,
        "SK_DPD_DEF": 0,
        "AMT_INST_MIN_REGULARITY_MISSING": 1 if amt_inst_min is None else 0,
        "CNT_INSTALMENT_MATURE_CUM_MISSING": 1 if cnt_inst_mature is None else 0,
        "STATUS_Active": status_active,
        "STATUS_Approved": 0,
        "STATUS_Completed": 1 - status_active,
        "STATUS_Demand": 0,
        "STATUS_Refused": 0,
        "STATUS_Sent proposal": 0,
        "STATUS_Signed": 0,
    }


def test_saved_preprocessing_artifacts_present() -> None:
    assert PREPROCESSING_CONFIG_PATH.exists()
    assert SCALER_PATH.exists()
    assert SPLIT_IDS_PATH.exists()

    preprocessor = TransactionPreprocessor()
    assert len(preprocessor.feature_columns) == 26
    assert len(preprocessor.numerical_features) == 17
    assert len(preprocessor.binary_features) == 9
    assert len(preprocessor.log_features) == 12
    assert preprocessor.max_sequence_length == 96
    assert preprocessor.training_medians == {
        "AMT_INST_MIN_REGULARITY": 0.0,
        "CNT_INSTALMENT_MATURE_CUM": 16.0,
    }

    splits = np.load(SPLIT_IDS_PATH)
    assert len(splits["train_ids"]) == 60833
    assert len(splits["val_ids"]) == 13036
    assert len(splits["test_ids"]) == 13036


def test_no_history_returns_no_history() -> None:
    agent = TransactionAgent()
    for empty_input in (None, [], pd.DataFrame()):
        result = agent.predict(empty_input, applicant_id=100001)
        assert result["status"] == "no_history"
        assert result["has_history"] is False
        assert result["sequence_length"] == 0
        assert result["default_probability"] is None
        assert result["predicted_class"] is None
        assert result["risk_label"] == "No credit-card history"


def test_raw_contract_aggregation_matches_notebook_01() -> None:
    raw_df = pd.DataFrame(
        [
            {
                "SK_ID_CURR": 186401,
                "SK_ID_PREV": 1,
                "MONTHS_BALANCE": -1,
                "AMT_BALANCE": 100.0,
                "AMT_CREDIT_LIMIT_ACTUAL": 50000,
                "AMT_RECEIVABLE_PRINCIPAL": 90.0,
                "AMT_DRAWINGS_CURRENT": 0.0,
                "AMT_DRAWINGS_ATM_CURRENT": np.nan,
                "AMT_DRAWINGS_OTHER_CURRENT": np.nan,
                "AMT_DRAWINGS_POS_CURRENT": np.nan,
                "AMT_INST_MIN_REGULARITY": np.nan,
                "AMT_PAYMENT_CURRENT": np.nan,
                "AMT_PAYMENT_TOTAL_CURRENT": 0.0,
                "CNT_DRAWINGS_CURRENT": 0,
                "CNT_DRAWINGS_ATM_CURRENT": np.nan,
                "CNT_DRAWINGS_OTHER_CURRENT": np.nan,
                "CNT_DRAWINGS_POS_CURRENT": np.nan,
                "CNT_INSTALMENT_MATURE_CUM": np.nan,
                "NAME_CONTRACT_STATUS": "Completed",
                "SK_DPD": 0,
                "SK_DPD_DEF": 0,
            },
            {
                "SK_ID_CURR": 186401,
                "SK_ID_PREV": 2,
                "MONTHS_BALANCE": -2,
                "AMT_BALANCE": 200.0,
                "AMT_CREDIT_LIMIT_ACTUAL": 50000,
                "AMT_RECEIVABLE_PRINCIPAL": 180.0,
                "AMT_DRAWINGS_CURRENT": 500.0,
                "AMT_DRAWINGS_ATM_CURRENT": 500.0,
                "AMT_DRAWINGS_OTHER_CURRENT": 0.0,
                "AMT_DRAWINGS_POS_CURRENT": 0.0,
                "AMT_INST_MIN_REGULARITY": 50.0,
                "AMT_PAYMENT_CURRENT": 100.0,
                "AMT_PAYMENT_TOTAL_CURRENT": 100.0,
                "CNT_DRAWINGS_CURRENT": 1,
                "CNT_DRAWINGS_ATM_CURRENT": 1.0,
                "CNT_DRAWINGS_OTHER_CURRENT": 0.0,
                "CNT_DRAWINGS_POS_CURRENT": 0.0,
                "CNT_INSTALMENT_MATURE_CUM": 4.0,
                "NAME_CONTRACT_STATUS": "Active",
                "SK_DPD": 3,
                "SK_DPD_DEF": 1,
            },
            {
                "SK_ID_CURR": 186401,
                "SK_ID_PREV": 3,
                "MONTHS_BALANCE": -2,
                "AMT_BALANCE": 300.0,
                "AMT_CREDIT_LIMIT_ACTUAL": 25000,
                "AMT_RECEIVABLE_PRINCIPAL": 270.0,
                "AMT_DRAWINGS_CURRENT": 0.0,
                "AMT_DRAWINGS_ATM_CURRENT": np.nan,
                "AMT_DRAWINGS_OTHER_CURRENT": np.nan,
                "AMT_DRAWINGS_POS_CURRENT": np.nan,
                "AMT_INST_MIN_REGULARITY": np.nan,
                "AMT_PAYMENT_CURRENT": np.nan,
                "AMT_PAYMENT_TOTAL_CURRENT": 0.0,
                "CNT_DRAWINGS_CURRENT": 0,
                "CNT_DRAWINGS_ATM_CURRENT": np.nan,
                "CNT_DRAWINGS_OTHER_CURRENT": np.nan,
                "CNT_DRAWINGS_POS_CURRENT": np.nan,
                "CNT_INSTALMENT_MATURE_CUM": np.nan,
                "NAME_CONTRACT_STATUS": "Completed",
                "SK_DPD": 7,
                "SK_DPD_DEF": 0,
            },
        ]
    )

    preprocessor = TransactionPreprocessor()
    monthly = preprocessor.to_monthly_dataframe(raw_df, applicant_id=186401)
    assert list(monthly["MONTHS_BALANCE"]) == [-2, -1]

    # Month -2 aggregated across contracts 2 and 3
    m2 = monthly.iloc[0]
    assert m2["AMT_BALANCE"] == pytest.approx(500.0)
    assert m2["AMT_CREDIT_LIMIT_ACTUAL"] == pytest.approx(75000.0)
    assert m2["SK_DPD"] == 7
    assert m2["SK_DPD_DEF"] == 1
    assert m2["STATUS_Active"] == 1
    assert m2["STATUS_Completed"] == 1
    assert m2["AMT_INST_MIN_REGULARITY_MISSING"] == 1
    assert m2["AMT_INST_MIN_REGULARITY"] == pytest.approx(50.0)

    # Month -1 had NaN installment values -> remains NaN until transform_monthly_dataframe
    m1 = monthly.iloc[1]
    assert pd.isna(m1["AMT_INST_MIN_REGULARITY"])
    assert pd.isna(m1["CNT_INSTALMENT_MATURE_CUM"])

    seq, meta = preprocessor.prepare_sequence(raw_df, applicant_id=186401)
    assert seq is not None
    assert seq.shape == (2, 26)
    assert seq.dtype == np.float32
    assert not np.isnan(seq).any()
    assert meta["sequence_length"] == 2


def test_preprocessing_math_and_chronological_sort() -> None:
    rows = [
        _sample_monthly_row(months_balance=-1, amt_inst_min=None, cnt_inst_mature=None),
        _sample_monthly_row(
            months_balance=-3,
            amt_balance=-500.0,
            amt_drawings_current=-100.0,
            amt_payment_current=0.0,
        ),
    ]
    preprocessor = TransactionPreprocessor()
    seq, meta = preprocessor.prepare_sequence(rows)
    assert seq is not None
    assert seq.shape == (2, 26)
    assert seq.dtype == np.float32
    assert not np.isnan(seq).any()
    assert meta["history_summary"]["oldest_month"] == -3
    assert meta["history_summary"]["most_recent_month"] == -1
    # Row 0 is month -3 (negative balance preserved after scaling), Row 1 is month -1 (missingness=1)
    idx_missing = preprocessor.feature_columns.index("AMT_INST_MIN_REGULARITY_MISSING")
    assert seq[0, idx_missing] == 0.0
    assert seq[1, idx_missing] == 1.0


def test_pad_sequences_uses_minus_999() -> None:
    seq_a = np.ones((2, 26), dtype=np.float32)
    seq_b = np.full((5, 26), 2.0, dtype=np.float32)
    batch = TransactionPreprocessor.pad_sequences([seq_a, seq_b])
    assert batch.shape == (2, 5, 26)
    assert batch.dtype == np.float32
    assert np.all(batch[0, :2, :] == 1.0)
    assert np.all(batch[0, 2:, :] == np.float32(PADDING_VALUE))
    assert np.all(batch[1, :, :] == 2.0)


def test_parquet_applicant_preprocessing_if_available() -> None:
    parquet_path = PROCESSED_DATA_DIR / "credit_card_monthly.parquet"
    if not parquet_path.exists():
        pytest.skip("Processed credit_card_monthly.parquet not available locally.")

    sample_df = pd.read_parquet(parquet_path, filters=[("SK_ID_CURR", "==", 100006)])
    assert len(sample_df) == 6

    preprocessor = TransactionPreprocessor()
    seq, meta = preprocessor.prepare_sequence(sample_df)
    assert seq is not None
    assert seq.shape == (6, 26)
    assert seq.dtype == np.float32
    assert not np.isnan(seq).any()
    assert meta["has_history"] is True


def test_missing_keras_model_handling(tmp_path: Path) -> None:
    missing_model = tmp_path / "nonexistent.keras"
    loader = TransactionGRUModel(model_path=missing_model)
    assert loader.is_available_locally is False
    with pytest.raises(FileNotFoundError, match="Google Drive"):
        loader.load()

    agent = TransactionAgent(model_path=missing_model)
    result = agent.predict(
        [_sample_monthly_row(applicant_id=100006)],
        applicant_id=100006,
        user_prompt="Summarize the transaction risk.",
        raise_on_missing_model=False,
    )
    assert result["status"] == "model_unavailable"
    assert result["has_history"] is True
    assert result["default_probability"] is None
    assert result["llm_explanation"]["status"] == "not_configured"
    assert "Summarize the transaction risk." in result["llm_explanation"]["prepared_prompt"]


def test_predict_threshold_classification_with_mocked_model() -> None:
    agent = TransactionAgent()
    assert agent.threshold == pytest.approx(DEFAULT_THRESHOLD)

    with patch.object(TransactionGRUModel, "predict_proba", return_value=np.array([0.70])):
        high_risk = agent.predict([_sample_monthly_row(applicant_id=1)], applicant_id=1)
        assert high_risk["status"] == "predicted"
        assert high_risk["predicted_class"] == 1
        assert high_risk["risk_label"] == "Payment difficulties"

    with patch.object(TransactionGRUModel, "predict_proba", return_value=np.array([0.50])):
        low_risk = agent.predict([_sample_monthly_row(applicant_id=2)], applicant_id=2)
        assert low_risk["status"] == "predicted"
        assert low_risk["predicted_class"] == 0
        assert low_risk["risk_label"] == "No payment difficulties"


def test_multi_applicant_dataframe_filtering() -> None:
    df = pd.DataFrame(
        [
            _sample_monthly_row(applicant_id=10, months_balance=-2),
            _sample_monthly_row(applicant_id=10, months_balance=-1),
            _sample_monthly_row(applicant_id=20, months_balance=-1),
        ]
    )
    preprocessor = TransactionPreprocessor()
    seq_10, meta_10 = preprocessor.prepare_sequence(df, applicant_id=10)
    assert seq_10 is not None and seq_10.shape == (2, 26)
    assert meta_10["sequence_length"] == 2

    seq_99, meta_99 = preprocessor.prepare_sequence(df, applicant_id=99)
    assert seq_99 is None
    assert meta_99["has_history"] is False


def test_llm_scaffolding_returns_not_configured() -> None:
    llm_wrapper = TransactionLLMService()
    response = llm_wrapper.explain_prediction(
        {
            "agent": "transaction_agent",
            "status": "predicted",
            "applicant_id": 123,
            "has_history": True,
            "sequence_length": 12,
            "default_probability": 0.42,
            "threshold": DEFAULT_THRESHOLD,
            "predicted_class": 0,
            "risk_label": "No payment difficulties",
            "history_summary": {"num_months": 12},
        },
        user_prompt="Why is this score below the threshold?",
    )
    assert response.status == "not_configured"
    assert response.text is None
    assert "0.42" in (response.prepared_prompt or "")
    assert "Why is this score below the threshold?" in (response.prepared_prompt or "")
