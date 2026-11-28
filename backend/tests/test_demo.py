"""Tests for real-record demo loading with small local fixtures."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from backend.demo import DemoScenarioService


@pytest.fixture
def demo_service(tmp_path: Path) -> DemoScenarioService:
    applications = pd.DataFrame(
        {
            "SK_ID_CURR": [100021, 100100, 100007],
            "AMT_CREDIT": [100000.0, 200000.0, 300000.0],
            "CODE_GENDER": ["M", "F", "F"],
            "TARGET": [0, 1, 0],  # must never leave the loader
        }
    )
    csv_path = tmp_path / "application_train.csv"
    applications.to_csv(csv_path, index=False)

    history = pd.DataFrame(
        {
            "SK_ID_CURR": [100021, 100021],
            "MONTHS_BALANCE": [-2, -1],
            "AMT_BALANCE": [100.0, 200.0],
            "STATUS_Active": [1, 1],
        }
    )
    parquet_path = tmp_path / "credit_card_monthly.parquet"
    history.to_parquet(parquet_path, index=False)

    return DemoScenarioService(csv_path, parquet_path)


def test_history_scenario_contains_real_rows_without_target(
    demo_service: DemoScenarioService,
) -> None:
    scenario = demo_service.get_scenario("history-100021")

    assert scenario["applicant_id"] == 100021
    assert "TARGET" not in scenario["application"]
    assert [row["MONTHS_BALANCE"] for row in scenario["transaction_history"]] == [-2, -1]


def test_no_history_scenario_has_none_history(demo_service: DemoScenarioService) -> None:
    scenario = demo_service.get_scenario("no-history-100007")

    assert scenario["applicant_id"] == 100007
    assert scenario["transaction_history"] is None
    assert "TARGET" not in scenario["application"]


def test_unknown_scenario_raises_key_error(demo_service: DemoScenarioService) -> None:
    with pytest.raises(KeyError):
        demo_service.get_scenario("missing")
