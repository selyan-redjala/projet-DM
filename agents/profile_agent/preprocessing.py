"""Feature preparation and preprocessing wrapper for the Profile Agent."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

import joblib
import numpy as np
import pandas as pd

from agents.profile_agent.config import (
    DAYS_EMPLOYED_SENTINEL,
    EXCLUDED_COLUMNS,
    PREPROCESSING_SUMMARY_PATH,
    PREPROCESSOR_PATH,
    load_preprocessing_summary,
)

ProfileInput = Union[pd.DataFrame, Mapping[str, Any], Sequence[Mapping[str, Any]]]


def prepare_profile_features(
    df: pd.DataFrame,
    categorical_cols: Optional[Sequence[str]] = None,
    expected_input_features: Optional[Sequence[str]] = None,
) -> pd.DataFrame:
    """Apply stateless feature preparation matching Section 12 of 04_random_forest_profile.ipynb.

    - Excludes ``SK_ID_CURR`` and ``TARGET`` if present.
    - Replaces ``DAYS_EMPLOYED == 365243`` with ``np.nan`` and adds ``DAYS_EMPLOYED_ANOMALY``.
    - Ensures expected input columns exist (filling missing optional columns with ``np.nan``)
      and preserves exact column ordering when ``expected_input_features`` is provided.
    - Normalizes categorical missing values to ``np.nan`` (``object`` dtype).
    """
    prepared = df.drop(columns=list(EXCLUDED_COLUMNS), errors="ignore").copy()

    if "DAYS_EMPLOYED" in prepared.columns:
        is_sentinel = (prepared["DAYS_EMPLOYED"] == DAYS_EMPLOYED_SENTINEL).fillna(False)
        prepared["DAYS_EMPLOYED_ANOMALY"] = is_sentinel.astype(np.int8)
        prepared["DAYS_EMPLOYED"] = prepared["DAYS_EMPLOYED"].replace(
            DAYS_EMPLOYED_SENTINEL, np.nan
        )

    if expected_input_features is not None:
        expected_list = list(expected_input_features)
        had_anomaly_col = "DAYS_EMPLOYED_ANOMALY" in prepared.columns
        prepared = prepared.reindex(columns=expected_list)
        if not had_anomaly_col and "DAYS_EMPLOYED_ANOMALY" in prepared.columns:
            prepared["DAYS_EMPLOYED_ANOMALY"] = np.int8(0)

    cat_cols_to_clean = (
        list(categorical_cols)
        if categorical_cols is not None
        else [c for c in prepared.columns if not pd.api.types.is_numeric_dtype(prepared[c])]
    )
    for col in cat_cols_to_clean:
        if col in prepared.columns:
            series = prepared[col].astype(object)
            prepared[col] = series.where(pd.notna(series), np.nan)

    return prepared


class ProfilePreprocessor:
    """Loads the fitted scikit-learn preprocessor and transforms raw applicant profiles."""

    def __init__(
        self,
        preprocessor_path: Path | str = PREPROCESSOR_PATH,
        summary_path: Path | str = PREPROCESSING_SUMMARY_PATH,
    ) -> None:
        self.preprocessor_path = Path(preprocessor_path)
        self.summary_path = Path(summary_path)
        self._preprocessor: Optional[Any] = None
        self._summary: Optional[Dict[str, Any]] = load_preprocessing_summary(self.summary_path)

    @property
    def is_available_locally(self) -> bool:
        """Return True if the fitted preprocessor artifact exists on disk."""
        return self.preprocessor_path.exists()

    def load(self) -> Any:
        """Load the saved ``profile_preprocessor.joblib`` without refitting."""
        if self._preprocessor is not None:
            return self._preprocessor

        if not self.preprocessor_path.exists():
            raise FileNotFoundError(
                f"Profile preprocessor artifact not found at '{self.preprocessor_path}'. "
                "Execute Section 12 of agents/profile_agent/notebooks/04_random_forest_profile.ipynb "
                "or place 'profile_preprocessor.joblib' in 'models/profile_agent/'."
            )

        self._preprocessor = joblib.load(self.preprocessor_path)
        return self._preprocessor

    def get_expected_input_features(self) -> Optional[List[str]]:
        """Return the ordered list of expected prepared input feature names, if known."""
        if self._summary is not None:
            num_cols = list(self._summary.get("numerical_input_features", []))
            cat_cols = list(self._summary.get("categorical_input_features", []))
            if num_cols or cat_cols:
                return num_cols + cat_cols

        preprocessor = self.load()
        if hasattr(preprocessor, "feature_names_in_"):
            return list(preprocessor.feature_names_in_)
        return None

    def get_categorical_features(self) -> Optional[List[str]]:
        """Return categorical input feature names recorded during training, if known."""
        if self._summary is not None and "categorical_input_features" in self._summary:
            return list(self._summary["categorical_input_features"])
        return None

    @staticmethod
    def coerce_dataframe(records: ProfileInput) -> pd.DataFrame:
        """Coerce a dict, sequence of dicts, or DataFrame into a non-empty DataFrame."""
        if records is None:
            raise ValueError("Applicant profile input cannot be None.")
        if isinstance(records, pd.DataFrame):
            if records.empty:
                raise ValueError("Applicant profile DataFrame cannot be empty.")
            return records.copy()
        if isinstance(records, Mapping):
            if not records:
                raise ValueError("Applicant profile dictionary cannot be empty.")
            return pd.DataFrame([dict(records)])
        if isinstance(records, Sequence) and not isinstance(records, (str, bytes)):
            if len(records) == 0:
                raise ValueError("Applicant profile record sequence cannot be empty.")
            if not all(isinstance(item, Mapping) for item in records):
                raise TypeError("Every element in a profile record sequence must be a mapping/dict.")
            return pd.DataFrame([dict(item) for item in records])
        raise TypeError(
            "Applicant profile input must be a pandas DataFrame, a dict, or a sequence of dicts."
        )

    @staticmethod
    def extract_applicant_ids(
        df: pd.DataFrame,
        override_id: Optional[int] = None,
    ) -> List[Optional[int]]:
        """Extract SK_ID_CURR per row, or use override_id for single-row inputs."""
        if override_id is not None and len(df) == 1:
            return [int(override_id)]
        if "SK_ID_CURR" in df.columns:
            ids: List[Optional[int]] = []
            for val in df["SK_ID_CURR"].tolist():
                ids.append(None if pd.isna(val) else int(val))
            return ids
        return [None] * len(df)

    def prepare(self, records: ProfileInput) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Coerce raw records and apply stateless feature preparation."""
        raw_df = self.coerce_dataframe(records)
        expected_features = self.get_expected_input_features()
        categorical_cols = self.get_categorical_features()

        # Guard against completely unrelated dictionaries containing zero known profile features
        if expected_features is not None:
            non_excluded_cols = [c for c in raw_df.columns if c not in EXCLUDED_COLUMNS]
            overlap = set(non_excluded_cols).intersection(expected_features)
            if not overlap:
                raise ValueError(
                    "Input does not contain any recognized Profile Agent feature columns."
                )

        prepared_df = prepare_profile_features(
            raw_df,
            categorical_cols=categorical_cols,
            expected_input_features=expected_features,
        )
        return raw_df, prepared_df

    def transform(
        self,
        records: ProfileInput,
        applicant_id: Optional[int] = None,
    ) -> Tuple[Any, Dict[str, Any]]:
        """Prepare and transform raw applicant records into the fitted feature space."""
        preprocessor = self.load()
        raw_df, prepared_df = self.prepare(records)
        transformed = preprocessor.transform(prepared_df)

        applicant_ids = self.extract_applicant_ids(raw_df, override_id=applicant_id)
        anomaly_flags = (
            prepared_df["DAYS_EMPLOYED_ANOMALY"].astype(int).tolist()
            if "DAYS_EMPLOYED_ANOMALY" in prepared_df.columns
            else [0] * len(prepared_df)
        )

        metadata: Dict[str, Any] = {
            "n_applicants": int(len(raw_df)),
            "applicant_ids": applicant_ids,
            "n_features_out": int(transformed.shape[1]),
            "days_employed_anomaly_flags": anomaly_flags,
        }
        return transformed, metadata
