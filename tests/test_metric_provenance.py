"""Regression tests for saved Transaction GRU metric provenance."""

from __future__ import annotations

import json

from agents.transaction_agent.config import EVALUATION_REPORT_PATH
from backend.catalog import CatalogService
from backend.metrics import MetricsService


def test_transaction_metrics_keep_operating_points_separate() -> None:
    report = json.loads(EVALUATION_REPORT_PATH.read_text(encoding="utf-8"))
    test = report["test"]
    at_threshold = test["classification_report"]["Payment difficulties"]
    keras_default = test["metrics"]

    catalog_test = CatalogService().metrics_detail()["transaction"]["test"]
    summary = MetricsService().get_summary()["transaction"]
    summary_test = summary["test"]

    assert catalog_test["threshold"] == test["threshold"]
    assert summary["threshold"] == test["threshold"]
    for payload in (catalog_test, summary_test):
        assert payload["precision"] == at_threshold["precision"]
        assert payload["recall"] == at_threshold["recall"]
        assert payload["f1_score"] == test["f1_score"]
        assert payload["accuracy"] == test["accuracy"]
        assert payload["precision_at_default_05"] == keras_default["precision"]
        assert payload["recall_at_default_05"] == keras_default["recall"]

    # The two precision/recall pairs are deliberately different operating points.
    assert catalog_test["precision"] != catalog_test["precision_at_default_05"]
