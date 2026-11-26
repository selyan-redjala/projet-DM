"""Random Forest model loader and inference wrapper for the Profile Agent."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional, Tuple

import joblib
import numpy as np
from scipy import sparse

from agents.profile_agent.config import DEFAULT_THRESHOLD, MODEL_PATH


class ProfileRandomForestModel:
    """Loads the trained Profile Agent Random Forest classifier for inference only."""

    def __init__(self, model_path: Path | str = MODEL_PATH) -> None:
        self.model_path = Path(model_path)
        self._model: Optional[Any] = None

    @property
    def is_available_locally(self) -> bool:
        """Return True if the trained Random Forest .joblib file exists on disk."""
        return self.model_path.exists()

    @property
    def is_loaded(self) -> bool:
        """Return True if the Random Forest model has been loaded into memory."""
        return self._model is not None

    def load(self) -> Any:
        """Load the saved ``profile_random_forest.joblib`` without retraining."""
        if self._model is not None:
            return self._model

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Trained Profile Random Forest model not found at '{self.model_path}'. "
                "Execute Sections 13–17 of agents/profile_agent/notebooks/04_random_forest_profile.ipynb "
                "and place 'profile_random_forest.joblib' in 'models/profile_agent/'."
            )

        self._model = joblib.load(self.model_path)
        return self._model

    @staticmethod
    def _validate_features(features: Any) -> Any:
        if sparse.issparse(features):
            if features.ndim != 2:
                raise ValueError(f"Expected 2D sparse matrix, got ndim={features.ndim}.")
            return features

        arr = np.asarray(features)
        if arr.ndim == 1:
            arr = np.expand_dims(arr, axis=0)
        elif arr.ndim != 2:
            raise ValueError(
                f"Expected 2D feature matrix (n_samples, n_features), got shape {arr.shape}."
            )
        return arr

    def predict_proba(self, features: Any) -> np.ndarray:
        """Predict default probabilities (class 1) for a 2D sparse or dense feature matrix."""
        matrix = self._validate_features(features)
        model = self.load()
        probs = np.asarray(model.predict_proba(matrix), dtype=np.float64)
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
        """Return ``(default_probabilities, predicted_classes)`` using the given threshold."""
        probs = self.predict_proba(features)
        classes = (probs >= float(threshold)).astype(np.int64)
        return probs, classes
