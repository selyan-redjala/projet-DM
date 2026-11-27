"""Real-applicant demo scenarios loaded from local Home Credit data.

The ``TARGET`` column is never read into scenario payloads. Probabilities shown
in the UI always come from live inference through the trained agents.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from src.common.config import DATA_DIR

APPLICATION_CSV = DATA_DIR / "raw" / "application_train.csv"
MONTHLY_PARQUET = DATA_DIR / "processed" / "credit_card_monthly.parquet"


@dataclass(frozen=True)
class DemoScenario:
    id: str
    title: str
    description: str
    applicant_id: int
    split: str
    has_transaction_history: bool


DEMO_SCENARIOS: tuple[DemoScenario, ...] = (
    DemoScenario(
        id="history-100021",
        title="Applicant 100021",
        description="Held-out test applicant with a real credit-card monthly history.",
        applicant_id=100021,
        split="test",
        has_transaction_history=True,
    ),
    DemoScenario(
        id="history-100100",
        title="Applicant 100100",
        description="Second held-out test applicant with a real credit-card monthly history.",
        applicant_id=100100,
        split="test",
        has_transaction_history=True,
    ),
    DemoScenario(
        id="no-history-100007",
        title="Applicant 100007",
        description="Held-out test applicant with no credit-card history; exercises the no_history route.",
        applicant_id=100007,
        split="test",
        has_transaction_history=False,
    ),
)


def _clean(value: Any) -> Any:
    """Convert pandas/numpy scalars to JSON-safe Python values."""
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "item"):
        try:
            value = value.item()
        except (ValueError, TypeError):
            pass
    if isinstance(value, float) and value != value:
        return None
    return value


class DemoScenarioService:
    """Load and cache real applicant records for demonstration."""

    def __init__(
        self,
        application_csv: Path = APPLICATION_CSV,
        monthly_parquet: Path = MONTHLY_PARQUET,
    ) -> None:
        self.application_csv = Path(application_csv)
        self.monthly_parquet = Path(monthly_parquet)
        self._applications: Optional[pd.DataFrame] = None
        self._history_cache: Dict[int, List[Dict[str, Any]]] = {}

    @staticmethod
    def list_scenarios() -> List[Dict[str, Any]]:
        """Return scenario metadata without loading applicant data."""
        return [
            {
                "id": scenario.id,
                "title": scenario.title,
                "description": scenario.description,
                "applicant_id": scenario.applicant_id,
                "split": scenario.split,
                "has_transaction_history": scenario.has_transaction_history,
            }
            for scenario in DEMO_SCENARIOS
        ]

    def get_scenario(self, scenario_id: str) -> Dict[str, Any]:
        """Return one scenario with its real application and optional history."""
        scenario = next((item for item in DEMO_SCENARIOS if item.id == scenario_id), None)
        if scenario is None:
            raise KeyError(f"Unknown demo scenario '{scenario_id}'.")

        application = self.get_application(scenario.applicant_id)
        history = (
            self.get_history(scenario.applicant_id)
            if scenario.has_transaction_history
            else None
        )
        return {
            "id": scenario.id,
            "title": scenario.title,
            "description": scenario.description,
            "applicant_id": scenario.applicant_id,
            "split": scenario.split,
            "has_transaction_history": scenario.has_transaction_history,
            "application": application,
            "transaction_history": history,
        }

    def get_application(self, applicant_id: int) -> Dict[str, Any]:
        """Return a real application row with TARGET excluded."""
        frame = self._load_applications()
        if applicant_id not in frame.index:
            raise KeyError(f"Applicant {applicant_id} is not present in application data.")
        row = frame.loc[applicant_id]
        record = {str(key): _clean(value) for key, value in row.items()}
        record.pop("TARGET", None)
        record["SK_ID_CURR"] = int(applicant_id)
        return record

    def get_history(self, applicant_id: int) -> List[Dict[str, Any]]:
        """Return real monthly credit-card records for one applicant."""
        if applicant_id in self._history_cache:
            return self._history_cache[applicant_id]
        if not self.monthly_parquet.exists():
            raise FileNotFoundError(f"Monthly transaction dataset not found: {self.monthly_parquet}")

        frame = pd.read_parquet(
            self.monthly_parquet,
            filters=[("SK_ID_CURR", "=", applicant_id)],
        )
        if "MONTHS_BALANCE" in frame.columns:
            frame = frame.sort_values("MONTHS_BALANCE", kind="stable")
        records = [
            {str(key): _clean(value) for key, value in row.items()}
            for row in frame.to_dict(orient="records")
        ]
        self._history_cache[applicant_id] = records
        return records

    def _load_applications(self) -> pd.DataFrame:
        if self._applications is not None:
            return self._applications
        if not self.application_csv.exists():
            raise FileNotFoundError(f"Application dataset not found: {self.application_csv}")

        header = pd.read_csv(self.application_csv, nrows=0)
        usable_columns = [column for column in header.columns if column != "TARGET"]
        frame = pd.read_csv(self.application_csv, usecols=usable_columns)
        frame["SK_ID_CURR"] = frame["SK_ID_CURR"].astype("int64")
        self._applications = frame.set_index("SK_ID_CURR", drop=False)
        return self._applications
