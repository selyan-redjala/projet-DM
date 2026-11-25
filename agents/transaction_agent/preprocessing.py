"""Exact preprocessing pipeline for the GRU Transaction Agent.

Reproduces the preprocessing established in:
- notebooks/01_home_credit_exploration.ipynb (raw contract-month aggregation)
- notebooks/02_data_cleaning.ipynb (median imputation, signed log1p, RobustScaler)
- agents/transaction_agent/notebooks/03_rnn_transactions.ipynb (chronological sorting, float32 casting, -999.0 padding)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

import joblib
import numpy as np
import pandas as pd

from agents.transaction_agent.config import (
    CONTRACT_STATUS_CATEGORIES,
    DRAWING_FILL_ZERO_FEATURES,
    GDRIVE_FINAL_DIR,
    INSTALLMENT_IMPUTATION_FEATURES,
    MAX_AGG_FEATURES,
    PADDING_VALUE,
    PREPROCESSING_CONFIG_PATH,
    SCALER_PATH,
    SUM_AGG_FEATURES,
    SUM_MIN_COUNT_1_FEATURES,
    load_preprocessing_config,
)

TransactionInput = Union[pd.DataFrame, Sequence[Mapping[str, Any]], None]


def signed_log1p(values: Union[pd.Series, np.ndarray]) -> Union[pd.Series, np.ndarray]:
    """Apply the training-time signed logarithmic transform: sign(x) * log1p(|x|)."""
    return np.sign(values) * np.log1p(np.abs(values))


class TransactionPreprocessor:
    """Prepares raw or monthly credit-card history for the Transaction GRU model."""

    def __init__(
        self,
        config_path: Path | str = PREPROCESSING_CONFIG_PATH,
        scaler_path: Path | str = SCALER_PATH,
    ) -> None:
        self.config_path = Path(config_path)
        self.scaler_path = Path(scaler_path)
        self.config: Dict[str, Any] = load_preprocessing_config(self.config_path)
        self.scaler = self._load_scaler(self.scaler_path)

        self.feature_columns: List[str] = list(self.config["feature_columns"])
        self.numerical_features: List[str] = list(self.config["numerical_features"])
        self.binary_features: List[str] = list(self.config["binary_features"])
        self.log_features: List[str] = list(self.config["log_features"])
        self.imputation_features: List[str] = list(self.config["imputation_features"])
        self.training_medians: Dict[str, float] = {
            col: float(val) for col, val in self.config["training_medians"].items()
        }
        self.max_sequence_length: int = int(self.config.get("max_sequence_length", 96))

    @staticmethod
    def _load_scaler(scaler_path: Path) -> Any:
        if not scaler_path.exists():
            raise FileNotFoundError(
                f"RobustScaler artifact not found at '{scaler_path}'. "
                f"Expected from Google Drive: {GDRIVE_FINAL_DIR}/transaction_robust_scaler.joblib"
            )
        return joblib.load(scaler_path)

    @staticmethod
    def _coerce_dataframe(records: TransactionInput) -> pd.DataFrame:
        if records is None:
            return pd.DataFrame()
        if isinstance(records, pd.DataFrame):
            return records.copy()
        if isinstance(records, Sequence):
            if len(records) == 0:
                return pd.DataFrame()
            return pd.DataFrame(list(records))
        raise TypeError(
            "Transaction history must be a pandas DataFrame, a sequence of dicts, or None."
        )

    @staticmethod
    def _is_raw_contract_format(df: pd.DataFrame) -> bool:
        """Detect raw credit_card_balance.csv schema vs pre-aggregated monthly schema."""
        return "NAME_CONTRACT_STATUS" in df.columns or "SK_ID_PREV" in df.columns

    def aggregate_raw_transactions(
        self,
        raw_df: pd.DataFrame,
        applicant_id: Optional[int] = None,
    ) -> pd.DataFrame:
        """Aggregate raw credit_card_balance.csv rows to one row per (applicant, month).

        Follows the exact rules from notebooks/01_home_credit_exploration.ipynb (Cells 60-68).
        """
        if raw_df.empty:
            return pd.DataFrame(columns=["SK_ID_CURR", "MONTHS_BALANCE"] + self.feature_columns)

        df = raw_df.copy()
        if "SK_ID_CURR" not in df.columns:
            df["SK_ID_CURR"] = applicant_id if applicant_id is not None else 0
        if "MONTHS_BALANCE" not in df.columns:
            raise ValueError("Raw transaction records must contain 'MONTHS_BALANCE'.")

        # 1. One-hot encode contract status using fixed training categories
        status_series = df["NAME_CONTRACT_STATUS"] if "NAME_CONTRACT_STATUS" in df.columns else pd.Series(
            ["Active"] * len(df), index=df.index
        )
        for category in CONTRACT_STATUS_CATEGORIES:
            df[f"STATUS_{category}"] = (status_series == category).astype(int)

        # 2. Create missingness indicators BEFORE imputation
        for col in INSTALLMENT_IMPUTATION_FEATURES:
            if col not in df.columns:
                df[col] = np.nan
            df[f"{col}_MISSING"] = df[col].isna().astype(int)

        # 3. Fill missing drawing features and AMT_PAYMENT_CURRENT with 0 (per notebook 01)
        for col in DRAWING_FILL_ZERO_FEATURES:
            if col not in df.columns:
                df[col] = 0.0
            df[col] = df[col].fillna(0.0)

        if "AMT_PAYMENT_CURRENT" not in df.columns:
            df["AMT_PAYMENT_CURRENT"] = 0.0
        df["AMT_PAYMENT_CURRENT"] = df["AMT_PAYMENT_CURRENT"].fillna(0.0)

        # Ensure remaining expected raw numerical columns exist
        for col in SUM_AGG_FEATURES + ["SK_DPD", "SK_DPD_DEF"]:
            if col not in df.columns:
                df[col] = 0.0

        # 4. Monthly aggregation per (SK_ID_CURR, MONTHS_BALANCE)
        agg_rules: Dict[str, Any] = {col: "sum" for col in SUM_AGG_FEATURES}
        for col in SUM_MIN_COUNT_1_FEATURES:
            agg_rules[col] = lambda x: x.sum(min_count=1)
        for col in MAX_AGG_FEATURES:
            agg_rules[col] = "max"

        monthly_df = (
            df.groupby(["SK_ID_CURR", "MONTHS_BALANCE"], sort=False)
            .agg(agg_rules)
            .reset_index()
            .sort_values(["SK_ID_CURR", "MONTHS_BALANCE"], ascending=[True, True])
            .reset_index(drop=True)
        )
        return monthly_df[["SK_ID_CURR", "MONTHS_BALANCE"] + self.feature_columns]

    def to_monthly_dataframe(
        self,
        records: TransactionInput,
        applicant_id: Optional[int] = None,
    ) -> pd.DataFrame:
        """Normalize raw or pre-aggregated inputs into sorted unscaled monthly records."""
        df = self._coerce_dataframe(records)
        if df.empty:
            return pd.DataFrame()

        if applicant_id is not None and "SK_ID_CURR" in df.columns:
            df = df[df["SK_ID_CURR"] == applicant_id].copy()
            if df.empty:
                return pd.DataFrame()

        if self._is_raw_contract_format(df):
            monthly_df = self.aggregate_raw_transactions(df, applicant_id=applicant_id)
        else:
            monthly_df = df.copy()
            missing_cols = [col for col in self.feature_columns if col not in monthly_df.columns]
            if missing_cols:
                raise ValueError(
                    "Monthly transaction DataFrame is missing required feature columns: "
                    f"{missing_cols}"
                )
            if "MONTHS_BALANCE" in monthly_df.columns:
                sort_cols = (
                    ["SK_ID_CURR", "MONTHS_BALANCE"]
                    if "SK_ID_CURR" in monthly_df.columns
                    else ["MONTHS_BALANCE"]
                )
                monthly_df = monthly_df.sort_values(sort_cols, ascending=True).reset_index(
                    drop=True
                )

        return monthly_df

    def summarize_monthly_history(self, monthly_df: pd.DataFrame) -> Dict[str, Any]:
        """Compute factual, unscaled summary statistics for reporting or LLM context."""
        if monthly_df.empty:
            return {"num_months": 0}

        summary: Dict[str, Any] = {"num_months": int(len(monthly_df))}
        if "MONTHS_BALANCE" in monthly_df.columns:
            summary["oldest_month"] = int(monthly_df["MONTHS_BALANCE"].min())
            summary["most_recent_month"] = int(monthly_df["MONTHS_BALANCE"].max())

        summary["latest_balance"] = float(monthly_df["AMT_BALANCE"].iloc[-1])
        summary["mean_balance"] = float(monthly_df["AMT_BALANCE"].mean())
        summary["latest_credit_limit"] = float(monthly_df["AMT_CREDIT_LIMIT_ACTUAL"].iloc[-1])
        summary["total_drawings"] = float(monthly_df["AMT_DRAWINGS_CURRENT"].sum())
        summary["total_payments"] = float(monthly_df["AMT_PAYMENT_TOTAL_CURRENT"].sum())
        summary["max_dpd"] = int(monthly_df["SK_DPD"].max())
        summary["max_dpd_def"] = int(monthly_df["SK_DPD_DEF"].max())
        summary["months_with_dpd"] = int((monthly_df["SK_DPD"] > 0).sum())
        return summary

    def transform_monthly_dataframe(self, monthly_df: pd.DataFrame) -> pd.DataFrame:
        """Apply median imputation, signed log1p, and saved RobustScaler."""
        if monthly_df.empty:
            return monthly_df.copy()

        df = monthly_df.copy()

        # 1. Impute using saved training-set medians
        for col in self.imputation_features:
            df[col] = df[col].astype(np.float64).fillna(self.training_medians[col])

        # 2. Cast numerical features to float64 before in-place transformations (avoids int64 dtype errors)
        for col in self.numerical_features:
            df[col] = df[col].astype(np.float64)

        # 3. Signed logarithmic transformation on the 12 log features
        for col in self.log_features:
            df[col] = signed_log1p(df[col].to_numpy(dtype=np.float64))

        # 4. Apply the saved RobustScaler (do NOT refit)
        scaled_values = self.scaler.transform(df[self.numerical_features])
        df[self.numerical_features] = scaled_values

        # 5. Ensure binary features remain numeric 0/1
        for col in self.binary_features:
            df[col] = df[col].astype(np.float32)

        return df

    def prepare_sequence(
        self,
        records: TransactionInput,
        applicant_id: Optional[int] = None,
    ) -> Tuple[Optional[np.ndarray], Dict[str, Any]]:
        """Preprocess a single applicant's history into a (seq_len, 26) float32 array.

        Returns ``(None, metadata)`` when the applicant has no credit-card history.
        """
        monthly_df = self.to_monthly_dataframe(records, applicant_id=applicant_id)
        if monthly_df.empty:
            return None, {"has_history": False, "sequence_length": 0, "history_summary": {"num_months": 0}}

        truncated = False
        if len(monthly_df) > self.max_sequence_length:
            monthly_df = monthly_df.iloc[-self.max_sequence_length :].reset_index(drop=True)
            truncated = True

        history_summary = self.summarize_monthly_history(monthly_df)
        transformed_df = self.transform_monthly_dataframe(monthly_df)
        sequence = transformed_df[self.feature_columns].to_numpy(dtype=np.float32)

        metadata = {
            "has_history": True,
            "sequence_length": int(sequence.shape[0]),
            "n_features": int(sequence.shape[1]),
            "truncated_to_max_length": truncated,
            "history_summary": history_summary,
        }
        return sequence, metadata

    @staticmethod
    def pad_sequences(
        sequences: Sequence[np.ndarray],
        max_len: Optional[int] = None,
        pad_value: float = PADDING_VALUE,
    ) -> np.ndarray:
        """Pad variable-length (T, 26) sequences into a (B, max_len, 26) float32 batch."""
        if not sequences:
            raise ValueError("Cannot pad an empty sequence list.")

        n_features = sequences[0].shape[1]
        target_len = max_len if max_len is not None else max(seq.shape[0] for seq in sequences)
        batch = np.full(
            shape=(len(sequences), target_len, n_features),
            fill_value=np.float32(pad_value),
            dtype=np.float32,
        )
        for idx, seq in enumerate(sequences):
            seq_len = min(seq.shape[0], target_len)
            batch[idx, :seq_len, :] = seq[-seq_len:]
        return batch
