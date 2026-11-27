"""Feature preparation for the Decision Agent Logistic Regression classifier.

The Decision Agent takes three input features derived from the meta-dataset
produced by the OOF pipeline:

    1. ``profile_default_probability``   – float in [0, 1]; never NaN.
    2. ``transaction_default_probability`` – float in [0, 1] OR NaN when the
       applicant has no transaction history.  NaN is imputed with
       ``TX_PROB_FILL_VALUE = 0.0`` via a constant ``SimpleImputer``.  The
       ``has_transaction_history`` feature already acts as the missingness
       indicator, so the constant imputation does **not** introduce leakage.
    3. ``has_transaction_history``        – binary int8 {0, 1}; never NaN.

``transaction_status`` is excluded: it is redundant with ``has_transaction_history``
(carries no additional information) and would add a text column of no ML value.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from agents.decision_agent.config import (
    DECISION_FEATURES,
    EXCLUDED_COLUMNS,
    RANDOM_STATE,
    TX_PROB_FILL_VALUE,
)


# ---------------------------------------------------------------------------
# Stateless feature-extraction helper
# ---------------------------------------------------------------------------


def prepare_decision_features(
    meta_df: pd.DataFrame,
    feature_columns: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Extract the three Decision Agent input features from a meta-dataset DataFrame.

    Parameters
    ----------
    meta_df:
        DataFrame containing at least the columns in ``DECISION_FEATURES``.
        May also contain ``SK_ID_CURR``, ``TARGET``, and ``transaction_status``
        (all of which are excluded automatically).
    feature_columns:
        Explicit ordered list of feature columns to return.  Defaults to
        ``DECISION_FEATURES``.  Pass a custom list when reproducing saved model
        predictions with a frozen feature order.

    Returns
    -------
    pd.DataFrame
        DataFrame with exactly ``feature_columns`` columns, in canonical order.
        ``transaction_default_probability`` NaN values are **not** imputed here –
        imputation is handled inside the sklearn ``Pipeline`` fitted on training data.

    Raises
    ------
    ValueError
        If any required feature column is missing from *meta_df*.
    """
    cols = list(feature_columns) if feature_columns is not None else list(DECISION_FEATURES)
    missing = [c for c in cols if c not in meta_df.columns]
    if missing:
        raise ValueError(
            f"prepare_decision_features: required columns missing from meta_df: {missing}. "
            f"Available columns: {list(meta_df.columns)}"
        )
    return meta_df[cols].copy()


def prepare_decision_target(meta_df: pd.DataFrame, target_column: str = "TARGET") -> np.ndarray:
    """Extract the target array from a meta-dataset DataFrame.

    Parameters
    ----------
    meta_df:
        DataFrame containing the ``target_column``.
    target_column:
        Name of the binary target column.  Defaults to ``'TARGET'``.

    Returns
    -------
    np.ndarray of dtype int64, shape (n_samples,).

    Raises
    ------
    ValueError
        If *target_column* is not present in *meta_df*.
    """
    if target_column not in meta_df.columns:
        raise ValueError(
            f"prepare_decision_target: '{target_column}' not found in meta_df. "
            f"Available columns: {list(meta_df.columns)}"
        )
    return meta_df[target_column].to_numpy(dtype=np.int64)


# ---------------------------------------------------------------------------
# Preprocessing transformer (sklearn Pipeline – imputer + scaler)
# ---------------------------------------------------------------------------


def build_decision_preprocessor() -> Pipeline:
    """Build the Decision Agent preprocessing pipeline (imputer → scaler).

    Returns a **fitted-ready** sklearn ``Pipeline`` consisting of:

    1. ``SimpleImputer(strategy='constant', fill_value=TX_PROB_FILL_VALUE)`` –
       fills ``transaction_default_probability`` NaN with 0.0.
    2. ``StandardScaler()`` – standardises all three features for Logistic
       Regression stability.

    The pipeline must be ``fit()``-ted on **training data only** before use.
    """
    return Pipeline(
        steps=[
            (
                "imputer",
                SimpleImputer(strategy="constant", fill_value=TX_PROB_FILL_VALUE),
            ),
            ("scaler", StandardScaler()),
        ]
    )


class DecisionPreprocessor:
    """Wrapper around the Decision Agent preprocessing sklearn Pipeline.

    This class provides a stable interface consistent with the other agent
    preprocessors in this project.  It wraps a ``Pipeline`` of ``SimpleImputer``
    + ``StandardScaler`` and enforces that the canonical feature order
    (``DECISION_FEATURES``) is always used.

    Usage
    -----
    ::

        preprocessor = DecisionPreprocessor()
        X_train = preprocessor.fit_transform(meta_train_df)
        X_val   = preprocessor.transform(meta_val_df)
    """

    def __init__(
        self,
        feature_columns: Optional[List[str]] = None,
    ) -> None:
        self.feature_columns: List[str] = (
            list(feature_columns) if feature_columns is not None else list(DECISION_FEATURES)
        )
        self._pipeline: Optional[Pipeline] = None

    # ------------------------------------------------------------------
    # Fit / transform interface
    # ------------------------------------------------------------------

    def fit(self, meta_df: pd.DataFrame) -> "DecisionPreprocessor":
        """Fit the imputer and scaler on training data only."""
        X_raw = prepare_decision_features(meta_df, self.feature_columns)
        pipeline = build_decision_preprocessor()
        pipeline.fit(X_raw.values)
        self._pipeline = pipeline
        return self

    def transform(self, meta_df: pd.DataFrame) -> np.ndarray:
        """Transform *meta_df* into a scaled float64 feature matrix.

        Parameters
        ----------
        meta_df:
            Raw meta-dataset DataFrame.  Must contain all ``feature_columns``.

        Returns
        -------
        np.ndarray of shape ``(n_samples, n_features)`` and dtype ``float64``.

        Raises
        ------
        RuntimeError
            If ``fit()`` has not been called yet.
        """
        if self._pipeline is None:
            raise RuntimeError(
                "DecisionPreprocessor has not been fitted. Call fit() on training data first."
            )
        X_raw = prepare_decision_features(meta_df, self.feature_columns)
        return self._pipeline.transform(X_raw.values).astype(np.float64)

    def fit_transform(self, meta_df: pd.DataFrame) -> np.ndarray:
        """Fit on and transform *meta_df* (training data only)."""
        self.fit(meta_df)
        return self.transform(meta_df)

    # ------------------------------------------------------------------
    # Convenience
    # ------------------------------------------------------------------

    @property
    def is_fitted(self) -> bool:
        """Return True if the internal pipeline has been fitted."""
        return self._pipeline is not None

    @property
    def n_features_in(self) -> int:
        """Number of input features expected."""
        return len(self.feature_columns)

    def get_preprocessing_summary(self) -> dict:
        """Return a JSON-serialisable summary of the preprocessing configuration."""
        return {
            "feature_columns": self.feature_columns,
            "n_features": len(self.feature_columns),
            "tx_prob_fill_value": TX_PROB_FILL_VALUE,
            "imputer_strategy": "constant",
            "scaler": "StandardScaler",
            "excluded_columns": list(EXCLUDED_COLUMNS),
            "notes": (
                "transaction_status excluded (redundant with has_transaction_history). "
                "transaction_default_probability NaN imputed with 0.0 (constant fill); "
                "has_transaction_history is the missingness indicator."
            ),
        }
