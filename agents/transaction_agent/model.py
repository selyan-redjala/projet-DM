"""GRU model loader and inference wrapper for the Transaction Agent.

Preserves the exact trained architecture from agents/transaction_agent/notebooks/03_rnn_transactions.ipynb:
- Input(shape=(None, 26))
- Masking(mask_value=-999.0)
- GRU(64)
- Dropout(0.3)
- Dense(32, activation="relu")
- Dense(1, activation="sigmoid")
Total parameters: 19,777.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import numpy as np

from agents.transaction_agent.config import (
    GDRIVE_FINAL_DIR,
    MODEL_PATH,
    PADDING_VALUE,
)


def _import_tensorflow() -> Any:
    try:
        import tensorflow as tf
    except ImportError as exc:
        raise ImportError(
            "TensorFlow is required to load or run the Transaction GRU model "
            "(trained with TensorFlow 2.21.0 in Google Colab). Install TensorFlow "
            "before calling model inference."
        ) from exc
    return tf


def build_transaction_gru_architecture(
    n_features: int = 26,
    mask_value: float = PADDING_VALUE,
) -> Any:
    """Construct the uncompiled/compiled reference GRU architecture (without training).

    This mirrors Cell 31 / Cell 70 of agents/transaction_agent/notebooks/03_rnn_transactions.ipynb.
    Inference should load the saved trained weights from ``transaction_gru_best.keras``.
    """
    tf = _import_tensorflow()
    return tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(None, n_features)),
            tf.keras.layers.Masking(mask_value=mask_value),
            tf.keras.layers.GRU(64),
            tf.keras.layers.Dropout(0.3),
            tf.keras.layers.Dense(32, activation="relu"),
            tf.keras.layers.Dense(1, activation="sigmoid"),
        ]
    )


class TransactionGRUModel:
    """Loads the saved trained Transaction Agent GRU model for inference only."""

    def __init__(self, model_path: Path | str = MODEL_PATH) -> None:
        self.model_path = Path(model_path)
        self._model: Optional[Any] = None

    @property
    def is_available_locally(self) -> bool:
        """Return True if the trained .keras file is present on disk."""
        return self.model_path.exists()

    @property
    def is_loaded(self) -> bool:
        """Return True if the Keras model has already been loaded into memory."""
        return self._model is not None

    def load(self) -> Any:
        """Load the saved Keras GRU checkpoint without retraining or modifying weights."""
        if self._model is not None:
            return self._model

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Trained Transaction GRU model not found at '{self.model_path}'. "
                f"This binary artifact is stored in Google Drive at "
                f"'{GDRIVE_FINAL_DIR}/transaction_gru_best.keras'. "
                "Copy it into 'models/transaction_agent/transaction_gru_best.keras' "
                "to run live GRU inference."
            )

        tf = _import_tensorflow()
        self._model = tf.keras.models.load_model(self.model_path)
        return self._model

    def predict_proba(self, sequences: np.ndarray) -> np.ndarray:
        """Predict default probabilities for a 2D (T, 26) or 3D (B, T, 26) float32 array."""
        arr = np.asarray(sequences, dtype=np.float32)
        if arr.ndim == 2:
            arr = np.expand_dims(arr, axis=0)
        elif arr.ndim != 3:
            raise ValueError(
                f"Expected 2D (seq_len, features) or 3D (batch, seq_len, features) array, "
                f"got shape {arr.shape}."
            )

        model = self.load()
        probs = model.predict(arr, verbose=0)
        return np.asarray(probs, dtype=np.float64).reshape(-1)
