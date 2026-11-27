"""Decision Agent model loader and inference wrapper.

Wraps the trained sklearn ``Pipeline`` (imputer → scaler → LogisticRegression)
for lazy-loaded, production-ready inference.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Optional, Tuple

import joblib
import numpy as np

from agents.decision_agent.config import DECISION_FEATURES, DEFAULT_THRESHOLD, PIPELINE_PATH


def _validate_threshold(threshold: Any) -> float:
    """Validate that *threshold* is a finite float in ``[0, 1]``."""
    try:
        value = float(threshold)
    except (TypeError, ValueError) as exc:
        raise TypeError(
            "DecisionLogisticModel: 'threshold' must be numeric, "
            f"got {type(threshold).__name__!r}."
        ) from exc
    if not math.isfinite(value):
        raise ValueError(
            f"DecisionLogisticModel: 'threshold' must be finite, got {value!r}."
        )
    if value < 0.0 or value > 1.0:
        raise ValueError(
            f"DecisionLogisticModel: 'threshold' must be in [0, 1], got {value!r}."
        )
    return value


class DecisionLogisticModel:
    """Loads the trained Decision Agent Logistic Regression pipeline for inference only.

    The pipeline artifact on disk is a fitted sklearn ``Pipeline`` produced by
    notebook Section 22 (``decision_agent_pipeline.joblib``).  It includes the
    ``SimpleImputer``, ``StandardScaler``, and ``LogisticRegression`` steps in
    sequence; call :meth:`predict_proba` with the **raw** (unscaled, with NaN)
    three-feature DataFrame or array.

    Parameters
    ----------
    pipeline_path:
        Path to ``decision_agent_pipeline.joblib``.  Defaults to
        :data:`agents.decision_agent.config.PIPELINE_PATH`.
    """

    def __init__(self, pipeline_path: Path | str = PIPELINE_PATH) -> None:
        self.pipeline_path = Path(pipeline_path)
        self._pipeline: Optional[Any] = None

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def is_available_locally(self) -> bool:
        """Return True if the trained pipeline .joblib file exists on disk."""
        return self.pipeline_path.exists()

    @property
    def is_loaded(self) -> bool:
        """Return True if the pipeline has been loaded into memory."""
        return self._pipeline is not None

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load(self) -> Any:
        """Load the saved ``decision_agent_pipeline.joblib`` without retraining.

        Returns
        -------
        The loaded sklearn Pipeline object.

        Raises
        ------
        FileNotFoundError
            If the pipeline artifact does not exist on disk.
        """
        if self._pipeline is not None:
            return self._pipeline

        if not self.pipeline_path.exists():
            raise FileNotFoundError(
                f"Trained Decision Agent pipeline not found at '{self.pipeline_path}'. "
                "Execute Sections 14–24 of "
                "agents/decision_agent/notebooks/05_logistic_regression.ipynb "
                "in Google Colab and place 'decision_agent_pipeline.joblib' "
                "in 'models/decision_agent/'."
            )

        self._pipeline = joblib.load(self.pipeline_path)
        return self._pipeline

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_features(features: Any) -> np.ndarray:
        """Coerce *features* to a validated 2D float64 array.

        Exactly three features are required, in :data:`DECISION_FEATURES` order:
        ``profile_default_probability``, ``transaction_default_probability``,
        ``has_transaction_history``.  DataFrames are checked by column name and
        order; arrays are checked by width.
        """
        columns = getattr(features, "columns", None)
        if columns is not None:
            column_list = list(columns)
            if column_list != DECISION_FEATURES:
                raise ValueError(
                    "DecisionLogisticModel: expected feature columns "
                    f"{DECISION_FEATURES} in order, got {column_list}."
                )

        try:
            arr = np.asarray(features, dtype=np.float64)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"DecisionLogisticModel: cannot convert features to float64 array. "
                f"Input type: {type(features).__name__}. Original error: {exc}"
            ) from exc

        if arr.ndim == 1:
            arr = np.expand_dims(arr, axis=0)
        elif arr.ndim != 2:
            raise ValueError(
                f"Expected 2D feature matrix (n_samples, n_features), got shape {arr.shape}."
            )

        expected = len(DECISION_FEATURES)
        if arr.shape[1] != expected:
            raise ValueError(
                f"DecisionLogisticModel: expected exactly {expected} features in order "
                f"{DECISION_FEATURES}, got {arr.shape[1]}."
            )
        return arr

    # ------------------------------------------------------------------
    # Inference
    # ------------------------------------------------------------------

    def predict_proba(self, features: Any) -> np.ndarray:
        """Return predicted default probabilities (class 1) for a feature matrix.

        Parameters
        ----------
        features:
            Raw (unscaled) feature matrix of shape ``(n_samples, 3)``.  May
            contain NaN in ``transaction_default_probability`` column – the
            pipeline's internal ``SimpleImputer`` handles it.

        Returns
        -------
        np.ndarray of shape ``(n_samples,)`` and dtype ``float64``, clipped to
        ``[0, 1]``.
        """
        arr = self._validate_features(features)
        pipeline = self.load()
        probs = np.asarray(pipeline.predict_proba(arr), dtype=np.float64)
        if probs.ndim != 2 or probs.shape[1] < 2:
            raise ValueError(
                f"Expected predict_proba output shape (n_samples, 2), got {probs.shape}."
            )
        return np.clip(probs[:, 1], 0.0, 1.0)

    def predict(
        self,
        features: Any,
        threshold: float = DEFAULT_THRESHOLD,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Return ``(default_probabilities, predicted_classes)`` for a feature matrix.

        Parameters
        ----------
        features:
            Raw (unscaled) feature matrix, shape ``(n_samples, 3)``.
        threshold:
            Classification threshold.  Must be a finite value in ``[0, 1]``.
            Defaults to :data:`DEFAULT_THRESHOLD`.

        Returns
        -------
        Tuple of:
        - ``default_probabilities`` – np.ndarray of float64, shape ``(n_samples,)``
        - ``predicted_classes``     – np.ndarray of int64, shape ``(n_samples,)``
        """
        threshold_value = _validate_threshold(threshold)
        probs = self.predict_proba(features)
        classes = (probs >= threshold_value).astype(np.int64)
        return probs, classes
