"""Configuration and artifact path definitions for the Decision Agent."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.common.config import DECISION_MODEL_DIR

# ---------------------------------------------------------------------------
# Artifact-root resolution
# ---------------------------------------------------------------------------

#: Canonical repository-relative Decision Agent artifact directory.
DEFAULT_MODEL_DIR: Path = DECISION_MODEL_DIR

#: Environment variable holding a persistent project root that contains
#: ``models/decision_agent`` (for example the Google Drive project root in
#: Colab).  When unset, :data:`DEFAULT_MODEL_DIR` is used.
ARTIFACT_ROOT_ENV_VAR: str = "DECISION_AGENT_PROJECT_ROOT"

_ARTIFACT_FILENAMES: Dict[str, str] = {
    "pipeline": "decision_agent_pipeline.joblib",
    "config": "decision_agent_config.json",
    "preprocessing_summary": "decision_preprocessing_summary.json",
    "validation_metrics": "decision_validation_metrics.json",
    "test_metrics": "decision_test_metrics.json",
    "model_selection": "decision_model_selection_results.json",
    "split_summary": "decision_split_summary.json",
    "report": "decision_evaluation_report.json",
}


def resolve_model_dir(project_root: Path | str | None = None) -> Path:
    """Resolve the Decision Agent artifact directory.

    Resolution order:

    1. Explicit ``project_root`` argument.
    2. ``DECISION_AGENT_PROJECT_ROOT`` environment variable.
    3. :data:`DEFAULT_MODEL_DIR` (repository-relative).

    Parameters
    ----------
    project_root:
        Optional project root that contains ``models/decision_agent``.

    Returns
    -------
    Path
        ``<project_root>/models/decision_agent`` when a root is configured,
        otherwise the repository-relative default.
    """
    if project_root is None:
        project_root = os.environ.get(ARTIFACT_ROOT_ENV_VAR)
    if project_root:
        return Path(project_root).expanduser() / "models" / "decision_agent"
    return DEFAULT_MODEL_DIR


def _artifact_paths(model_dir: Path) -> Dict[str, Path]:
    """Return every Decision Agent artifact path under *model_dir*."""
    return {
        name: model_dir / filename for name, filename in _ARTIFACT_FILENAMES.items()
    }


def decision_artifact_paths(
    project_root: Path | str | None = None,
) -> Dict[str, Path]:
    """Return all Decision Agent artifact paths for a resolved project root.

    The returned mapping includes a ``model_dir`` key alongside the eight
    artifact paths.  Passing *project_root* overrides the environment variable
    for this call only.
    """
    model_dir = resolve_model_dir(project_root)
    paths = _artifact_paths(model_dir)
    paths["model_dir"] = model_dir
    return paths


# ---------------------------------------------------------------------------
# Directory / file paths
# ---------------------------------------------------------------------------

AGENT_DIR = Path(__file__).resolve().parent
NOTEBOOK_PATH = AGENT_DIR / "notebooks" / "05_logistic_regression.ipynb"

MODEL_DIR = resolve_model_dir()
OOF_CACHE_DIR = MODEL_DIR / "oof_cache"

_ARTIFACT_PATHS = _artifact_paths(MODEL_DIR)

PIPELINE_PATH = _ARTIFACT_PATHS["pipeline"]
CONFIG_PATH = _ARTIFACT_PATHS["config"]
PREPROCESSING_SUMMARY_PATH = _ARTIFACT_PATHS["preprocessing_summary"]
VALIDATION_METRICS_PATH = _ARTIFACT_PATHS["validation_metrics"]
TEST_METRICS_PATH = _ARTIFACT_PATHS["test_metrics"]
MODEL_SELECTION_PATH = _ARTIFACT_PATHS["model_selection"]
SPLIT_SUMMARY_PATH = _ARTIFACT_PATHS["split_summary"]
REPORT_PATH = _ARTIFACT_PATHS["report"]

# Meta-dataset files produced by the OOF pipeline (Sections 1–13 of the notebook)
META_TRAIN_PATH = OOF_CACHE_DIR / "meta_train_oof.parquet"
META_VAL_PATH = OOF_CACHE_DIR / "meta_val.parquet"
META_TEST_PATH = OOF_CACHE_DIR / "meta_test.parquet"

# ---------------------------------------------------------------------------
# Feature / column constants
# ---------------------------------------------------------------------------

#: Ordered list of model input features (canonical order used throughout)
DECISION_FEATURES: List[str] = [
    "profile_default_probability",
    "transaction_default_probability",
    "has_transaction_history",
]

TARGET_COLUMN: str = "TARGET"
ID_COLUMN: str = "SK_ID_CURR"

#: Columns dropped before model input (non-feature columns in the meta-dataset)
EXCLUDED_COLUMNS: Tuple[str, ...] = ("SK_ID_CURR", "TARGET", "transaction_status")

#: Fill value for ``transaction_default_probability`` when applicant has no history.
#: ``has_transaction_history`` already acts as the missingness indicator so we use
#: a fixed constant rather than the median to avoid any data-split leakage.
TX_PROB_FILL_VALUE: float = 0.0

DEFAULT_THRESHOLD: float = 0.5
RANDOM_STATE: int = 42

# ---------------------------------------------------------------------------
# Private helper
# ---------------------------------------------------------------------------


def _load_json_if_exists(path: Path | str) -> Optional[Dict[str, Any]]:
    target = Path(path)
    if not target.exists():
        return None
    with target.open("r", encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Public loaders
# ---------------------------------------------------------------------------


def load_config(config_path: Path | str = CONFIG_PATH) -> Optional[Dict[str, Any]]:
    """Load the saved Decision Agent model config JSON if available locally."""
    return _load_json_if_exists(config_path)


def load_preprocessing_summary(
    summary_path: Path | str = PREPROCESSING_SUMMARY_PATH,
) -> Optional[Dict[str, Any]]:
    """Load the saved preprocessing summary JSON if available locally."""
    return _load_json_if_exists(summary_path)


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
    config_path: Path | str = CONFIG_PATH,
    fallback: float = DEFAULT_THRESHOLD,
) -> float:
    """Return the validation-selected classification threshold from config, or fallback."""
    cfg = load_config(config_path)
    if cfg is not None and "selected_threshold" in cfg:
        return float(cfg["selected_threshold"])
    return float(fallback)
