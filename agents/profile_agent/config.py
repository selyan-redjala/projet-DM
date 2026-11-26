"""Configuration and artifact path definitions for the Profile Agent."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from src.common.config import PROFILE_MODEL_DIR

AGENT_DIR = Path(__file__).resolve().parent
NOTEBOOK_PATH = AGENT_DIR / "notebooks" / "04_random_forest_profile.ipynb"

MODEL_DIR = PROFILE_MODEL_DIR
PREPROCESSOR_PATH = MODEL_DIR / "profile_preprocessor.joblib"
PREPROCESSING_SUMMARY_PATH = MODEL_DIR / "profile_preprocessing_summary.json"
SPLIT_IDS_PATH = MODEL_DIR / "profile_split_ids.npz"

MODEL_PATH = MODEL_DIR / "profile_random_forest.joblib"
MODEL_CONFIG_PATH = MODEL_DIR / "profile_model_config.json"
VALIDATION_METRICS_PATH = MODEL_DIR / "profile_validation_metrics.json"
TEST_METRICS_PATH = MODEL_DIR / "profile_test_metrics.json"
FEATURE_IMPORTANCE_PATH = MODEL_DIR / "profile_feature_importance.csv"

DAYS_EMPLOYED_SENTINEL: int = 365243
EXCLUDED_COLUMNS = ("SK_ID_CURR", "TARGET")
DEFAULT_THRESHOLD: float = 0.5


def _load_json_if_exists(path: Path | str) -> Optional[Dict[str, Any]]:
    target = Path(path)
    if not target.exists():
        return None
    with target.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_preprocessing_summary(
    summary_path: Path | str = PREPROCESSING_SUMMARY_PATH,
) -> Optional[Dict[str, Any]]:
    """Load the saved preprocessing summary JSON if available locally."""
    return _load_json_if_exists(summary_path)


def load_model_config(
    config_path: Path | str = MODEL_CONFIG_PATH,
) -> Optional[Dict[str, Any]]:
    """Load the saved Random Forest model config JSON if available locally."""
    return _load_json_if_exists(config_path)


def load_validation_metrics(
    metrics_path: Path | str = VALIDATION_METRICS_PATH,
) -> Optional[Dict[str, Any]]:
    """Load the saved validation metrics JSON if available locally."""
    return _load_json_if_exists(metrics_path)


def load_test_metrics(
    metrics_path: Path | str = TEST_METRICS_PATH,
) -> Optional[Dict[str, Any]]:
    """Load the saved test metrics JSON if available locally."""
    return _load_json_if_exists(metrics_path)


def get_selected_threshold(
    config_path: Path | str = MODEL_CONFIG_PATH,
    fallback: float = DEFAULT_THRESHOLD,
) -> float:
    """Return the validation-selected classification threshold from model config, or fallback."""
    config = load_model_config(config_path)
    if config is not None and "selected_threshold" in config:
        return float(config["selected_threshold"])
    return float(fallback)
