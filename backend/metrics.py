"""Read saved evaluation artifacts for the transparency dashboard."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

from agents.decision_agent.config import decision_artifact_paths
from agents.profile_agent.config import (
    MODEL_CONFIG_PATH as PROFILE_MODEL_CONFIG_PATH,
)
from agents.profile_agent.config import (
    TEST_METRICS_PATH as PROFILE_TEST_METRICS_PATH,
)
from agents.profile_agent.config import (
    VALIDATION_METRICS_PATH as PROFILE_VALIDATION_METRICS_PATH,
)
from agents.transaction_agent.config import EVALUATION_REPORT_PATH


def _load(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return payload if isinstance(payload, dict) else None


def _first(mapping: Optional[Mapping[str, Any]], *keys: str, default: Any = None) -> Any:
    if not mapping:
        return default
    for key in keys:
        if key in mapping:
            return mapping[key]
    return default


class MetricsService:
    """Expose only saved metrics; no metric is invented in application code."""

    def get_summary(self) -> Dict[str, Any]:
        """Return transaction, profile and decision metrics from saved artifacts."""
        return {
            "transaction": self._transaction(),
            "profile": self._profile(),
            "decision": self._decision(),
        }

    def _transaction(self) -> Dict[str, Any]:
        report = _load(EVALUATION_REPORT_PATH)
        test = _first(report, "test", "test_metrics", default={}) or {}
        validation = _first(report, "validation", "val", default={}) or {}
        test_metrics = _first(test, "metrics", default={}) or {}
        at_threshold = ((test.get("classification_report") or {}).get("Payment difficulties") or {})
        model_selection = _first(report, "model_selection", default={}) or {}
        return {
            "source": "transaction_evaluation_report.json" if report is not None else None,
            "available": report is not None,
            "threshold": _first(test, "threshold", default=_first(validation, "optimal_threshold")),
            "validation": {
                "pr_auc": _first(
                    model_selection,
                    "original_validation_pr_auc",
                    default=_first(validation, "pr_auc"),
                ),
                "roc_auc": _first(validation, "roc_auc"),
                "f1_score": _first(validation, "f1_score"),
            },
            "test": {
                "pr_auc": _first(test_metrics, "pr_auc", default=_first(test, "pr_auc")),
                "roc_auc": _first(test_metrics, "roc_auc", default=_first(test, "roc_auc")),
                "precision": _first(at_threshold, "precision"),
                "recall": _first(at_threshold, "recall"),
                "f1_score": _first(test, "f1_score", default=_first(test_metrics, "f1_score")),
                "accuracy": _first(test, "accuracy", default=_first(test_metrics, "accuracy")),
                "precision_at_default_05": _first(test_metrics, "precision"),
                "recall_at_default_05": _first(test_metrics, "recall"),
            },
            # Raw saved reports are intentionally omitted; aggregate values above
            # are read from the same artifacts without changing any calculation.
            "raw": None,
        }

    def _profile(self) -> Dict[str, Any]:
        validation = _load(PROFILE_VALIDATION_METRICS_PATH)
        test = _load(PROFILE_TEST_METRICS_PATH)
        config = _load(PROFILE_MODEL_CONFIG_PATH)
        selected = _first(validation, "selected", default={}) or {}
        return {
            "source": (
                "profile_validation_metrics.json"
                if validation is not None or test is not None
                else None
            ),
            "available": validation is not None or test is not None,
            "threshold": _first(
                config,
                "selected_threshold",
                default=_first(validation, "selected_threshold"),
            ),
            "validation": {
                "pr_auc": _first(validation, "val_pr_auc", default=_first(selected, "val_pr_auc")),
                "roc_auc": _first(validation, "val_roc_auc", default=_first(selected, "val_roc_auc")),
                "f1_score": _first(selected, "f1_score", default=_first(validation, "f1_score")),
            },
            "test": {
                "pr_auc": _first(test, "test_pr_auc", default=_first(test, "pr_auc")),
                "roc_auc": _first(test, "test_roc_auc", default=_first(test, "roc_auc")),
                "precision": _first(test, "precision"),
                "recall": _first(test, "recall"),
                "f1_score": _first(test, "f1_score"),
            },
            "raw": None,
        }

    def _decision(self) -> Dict[str, Any]:
        paths = decision_artifact_paths()
        config = _load(paths["config"])
        validation = _load(paths["validation_metrics"])
        test = _load(paths["test_metrics"])
        selected = _first(validation, "selected_model", default={}) or {}
        val_metrics = _first(validation, "metrics", default={}) or {}
        test_metrics = _first(test, "metrics", default={}) or {}
        return {
            "source": (
                "decision_validation_metrics.json"
                if config is not None or validation is not None or test is not None
                else None
            ),
            "available": config is not None or validation is not None or test is not None,
            "threshold": _first(config, "selected_threshold", default=_first(validation, "selected_threshold")),
            "validation": {
                "pr_auc": _first(val_metrics, "pr_auc", default=_first(selected, "val_pr_auc")),
                "roc_auc": _first(val_metrics, "roc_auc", default=_first(selected, "val_roc_auc")),
                "f1_score": _first(val_metrics, "f1_score"),
            },
            "test": {
                "pr_auc": _first(test_metrics, "pr_auc", default=_first(test, "test_pr_auc")),
                "roc_auc": _first(test_metrics, "roc_auc", default=_first(test, "test_roc_auc")),
                "precision": _first(test_metrics, "precision"),
                "recall": _first(test_metrics, "recall"),
                "f1_score": _first(test_metrics, "f1_score"),
            },
            "raw": None,
        }
