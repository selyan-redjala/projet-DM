"""Deterministic synthetic applicant and monthly-history generation.

All generating statistics come from the training split or from preprocessing
artifacts fitted on the training split only. TARGET and held-out observations
are never read. Generated records are clearly marked as synthetic.
"""

from __future__ import annotations

import math
import random
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from agents.profile_agent.config import (
    PREPROCESSOR_PATH as PROFILE_PREPROCESSOR_PATH,
)
from agents.profile_agent.agent import ProfileAgent
from agents.transaction_agent.agent import TransactionAgent
from agents.transaction_agent.config import CONTRACT_STATUS_CATEGORIES
from backend.catalog import CatalogService

_QUANTILES = (0.05, 0.25, 0.5, 0.75, 0.95)


def _interpolate(record: Mapping[str, Any], q: float) -> Optional[float]:
    values = [record.get(f"p{int(p * 100):02d}") for p in _QUANTILES]
    if any(v is None or not math.isfinite(float(v)) for v in values):
        return record.get("median") if record.get("median") is not None else None
    numbers = [float(v) for v in values]
    q = max(_QUANTILES[0], min(_QUANTILES[-1], q))
    for i in range(len(_QUANTILES) - 1):
        if _QUANTILES[i] <= q <= _QUANTILES[i + 1]:
            fraction = (q - _QUANTILES[i]) / (_QUANTILES[i + 1] - _QUANTILES[i])
            return numbers[i] + fraction * (numbers[i + 1] - numbers[i])
    return numbers[-1]


def _clamp(value: float, low: float = 0.02, high: float = 0.98) -> float:
    return min(high, max(low, value))


class SyntheticService:
    """Create plausible records from training-only statistics."""

    def __init__(self, catalog: Optional[CatalogService] = None) -> None:
        self.catalog = catalog or CatalogService()

    # --------------------------------------------------------------- profile
    def generate_profile(
        self,
        seed: int = 42,
        risk_bias: float = 0.0,
        applicant_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        rng = random.Random(int(seed))
        bias = max(-1.0, min(1.0, float(risk_bias)))
        latent = max(-2.0, min(2.0, rng.gauss(0.0, 1.0) + bias))
        schema = self.catalog.profile_schema()
        stats = self.catalog.profile_stats()
        record: Dict[str, Any] = {}

        for feature in schema["features"]:
            name = feature["name"]
            if feature["type"] == "categorical":
                detail = stats["categorical"].get(name, {})
                categories = [str(c) for c in (detail.get("categories") or feature.get("categories") or [])]
                probabilities = detail.get("probabilities") or None
                if not categories:
                    categories = ["MISSING"]
                record[name] = rng.choices(categories, weights=probabilities, k=1)[0]
                continue

            detail = stats["numeric"].get(name, {})
            q = rng.uniform(0.06, 0.94)
            if name.startswith("EXT_SOURCE_"):
                q = _clamp(0.52 - 0.20 * latent + rng.gauss(0, 0.06))
            elif name == "DAYS_BIRTH":
                q = _clamp(0.50 - 0.20 * latent + rng.gauss(0, 0.05))
            elif name == "DAYS_EMPLOYED":
                q = _clamp(0.46 - 0.18 * latent + rng.gauss(0, 0.06))
            elif name in {"AMT_INCOME_TOTAL", "AMT_CREDIT", "AMT_ANNUITY", "AMT_GOODS_PRICE"}:
                q = _clamp(0.48 + 0.13 * latent + rng.gauss(0, 0.07))
            value = _interpolate(detail, q)
            if value is None:
                value = 0.0
            if name == "DAYS_EMPLOYED":
                value = -abs(value)  # the 365243 sentinel is never generated
            if name == "CNT_CHILDREN":
                value = float(value)
            magnitude = abs(value)
            decimals = 0 if magnitude >= 100 else (2 if magnitude < 10 else 1)
            record[name] = round(float(value), decimals)

        record["SK_ID_CURR"] = int(applicant_id if applicant_id is not None else 9_000_000 + int(seed) % 1_000_000)
        return {
            "application": record,
            "metadata": {
                "synthetic": True,
                "source": stats["source"],
                "seed": int(seed),
                "risk_bias": bias,
                "feature_count": schema["input_count"],
                "target_included": False,
                "note": "Generated from training-only statistics. No TARGET value or held-out observation was used.",
            },
        }

    # ------------------------------------------------------------- history
    def generate_history(
        self,
        seed: int = 42,
        months: int = 12,
        risk_bias: float = 0.0,
        applicant_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        rng = random.Random(int(seed) + 7919)
        bias = max(-1.0, min(1.0, float(risk_bias)))
        latent = max(-2.0, min(2.0, rng.gauss(0.0, 1.0) + bias))
        schema = self.catalog.transaction_schema()
        numeric_stats = self.catalog.transaction_stats()["numeric"]
        feature_names = [item["name"] for item in schema["features"]]
        status_cols = [f"STATUS_{c}" for c in CONTRACT_STATUS_CATEGORIES]
        probabilities = self.catalog.transaction_stats().get("status_probabilities") or {}
        weights = [max(0.001, float(probabilities.get(col, 0.15))) for col in status_cols]
        if not probabilities:
            weights = [0.55, 0.05, 0.25, 0.08, 0.03, 0.02, 0.02]

        def center(name: str, fallback: float) -> float:
            detail = numeric_stats.get(name, {})
            value = detail.get("median")
            return float(value) if value is not None and math.isfinite(float(value)) else fallback

        limit = max(10_000.0, center("AMT_CREDIT_LIMIT_ACTUAL", 100_000.0))
        balance = limit * _clamp(0.18 + 0.12 * latent + rng.uniform(-0.05, 0.05), 0.03, 0.75)
        months = max(1, min(int(schema["max_sequence_length"]), int(months)))
        records: List[Dict[str, Any]] = []

        for step in range(months):
            status_index = rng.choices(range(len(status_cols)), weights=weights, k=1)[0]
            month_limit = round(limit * rng.uniform(0.94, 1.04), 2)
            balance = max(0.0, balance * rng.uniform(0.93, 1.05) + rng.gauss(0, limit * 0.01))
            payment = round(min(balance, month_limit * rng.uniform(0.01, 0.05)), 2)
            drawings_current = round(month_limit * rng.uniform(0.002, 0.05) * (1 + 0.4 * max(latent, 0)), 2)
            drawings_atm = round(drawings_current * rng.uniform(0.1, 0.5), 2)
            drawings_other = round(drawings_current * rng.uniform(0.0, 0.15), 2)
            drawings_pos = max(0.0, drawings_current - drawings_atm - drawings_other)
            receivable = round(balance * rng.uniform(0.2, 0.8), 2)
            dpd_chance = _clamp(0.03 + 0.12 * max(latent, 0), 0.01, 0.35)
            dpd = rng.choices(
                [0, rng.randint(1, 12), rng.randint(13, 60)],
                weights=[1.0 - dpd_chance, dpd_chance * 0.7, dpd_chance * 0.3],
                k=1,
            )[0]

            row: Dict[str, Any] = {name: 0.0 for name in feature_names}
            row.update(
                {
                    "AMT_BALANCE": round(balance, 2),
                    "AMT_CREDIT_LIMIT_ACTUAL": month_limit,
                    "AMT_RECEIVABLE_PRINCIPAL": receivable,
                    "AMT_DRAWINGS_CURRENT": drawings_current,
                    "AMT_DRAWINGS_ATM_CURRENT": drawings_atm,
                    "AMT_DRAWINGS_OTHER_CURRENT": drawings_other,
                    "AMT_DRAWINGS_POS_CURRENT": round(drawings_pos, 2),
                    "AMT_PAYMENT_CURRENT": payment,
                    "AMT_PAYMENT_TOTAL_CURRENT": round(payment * rng.uniform(1.0, 1.3), 2),
                    "CNT_DRAWINGS_CURRENT": rng.randint(0, 8),
                    "CNT_DRAWINGS_ATM_CURRENT": rng.randint(0, 4),
                    "CNT_DRAWINGS_OTHER_CURRENT": rng.randint(0, 2),
                    "CNT_DRAWINGS_POS_CURRENT": rng.randint(0, 4),
                    "AMT_INST_MIN_REGULARITY": round(month_limit * rng.uniform(0.01, 0.04), 2),
                    "CNT_INSTALMENT_MATURE_CUM": float(months - step + rng.randint(0, 6)),
                    "SK_DPD": int(dpd),
                    "SK_DPD_DEF": int(dpd if dpd == 0 or rng.random() < 0.3 else 0),
                }
            )
            for index, col in enumerate(status_cols):
                row[col] = 1 if index == status_index else 0
            for col, flag in (
                ("AMT_INST_MIN_REGULARITY", "AMT_INST_MIN_REGULARITY_MISSING"),
                ("CNT_INSTALMENT_MATURE_CUM", "CNT_INSTALMENT_MATURE_CUM_MISSING"),
            ):
                missing = 1 if rng.random() < 0.04 else 0
                row[flag] = missing
                if missing:
                    row[col] = None
            row["MONTHS_BALANCE"] = -(months - step)
            row["SK_ID_CURR"] = int(applicant_id if applicant_id is not None else 9_000_000 + int(seed) % 1_000_000)
            records.append({key: row.get(key) for key in feature_names + ["MONTHS_BALANCE", "SK_ID_CURR"]})

        return {
            "history": records,
            "metadata": {
                "synthetic": True,
                "source": self.catalog.transaction_stats()["source"],
                "seed": int(seed),
                "risk_bias": bias,
                "months": months,
                "max_sequence_length": schema["max_sequence_length"],
                "target_included": False,
                "note": "Generated from training-only monthly statistics and the saved RobustScaler metadata.",
            },
        }

    # --------------------------------------------------------------- previews
    def preview_transaction(self, records: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
        agent = TransactionAgent()
        sequence, metadata = agent.prepare_input(list(records))
        if sequence is None:
            return {"status": "no_history", "metadata": metadata}
        feature_names = [item["name"] for item in self.catalog.transaction_schema()["features"]]
        selected = ["AMT_BALANCE", "AMT_CREDIT_LIMIT_ACTUAL", "AMT_DRAWINGS_CURRENT", "AMT_PAYMENT_TOTAL_CURRENT", "SK_DPD"]
        comparisons = []
        for name in selected:
            if name not in feature_names:
                continue
            index = feature_names.index(name)
            comparisons.append(
                {
                    "name": name,
                    "original": [
                        (record.get(name) if record.get(name) is not None else None)
                        for record in records[-sequence.shape[0] :]
                    ],
                    "transformed": [float(v) for v in sequence[:, index]],
                }
            )
        schema = self.catalog.transaction_schema()
        padded_shape = [schema["max_sequence_length"], len(feature_names)]
        return {
            "status": "ok",
            "metadata": metadata,
            "sequence_shape": [int(sequence.shape[0]), int(sequence.shape[1])],
            "sequence": [[float(v) for v in row] for row in sequence],
            "feature_names": feature_names,
            "comparisons": comparisons,
            "padding": {
                "max_length": schema["max_sequence_length"],
                "pad_value": schema["padding_value"],
                "padded_shape": padded_shape,
                "pad_rows": max(0, padded_shape[0] - int(sequence.shape[0])),
                "example_pad_row": [float(schema["padding_value"])] * len(feature_names),
            },
        }

    def preview_profile(self, application: Mapping[str, Any]) -> Dict[str, Any]:
        agent = ProfileAgent()
        transformed, metadata = agent.prepare_input(dict(application))
        import joblib

        fitted = joblib.load(PROFILE_PREPROCESSOR_PATH)
        names = [str(n) for n in fitted.get_feature_names_out()]
        sparse = bool(hasattr(transformed, "toarray"))
        dense = transformed.toarray() if sparse else np.asarray(transformed)
        values = dense[0] if dense.ndim == 2 else dense
        sample = [
            {"feature": name, "value": float(values[i])}
            for i, name in enumerate(names[:24])
        ]
        return {
            "status": "ok",
            "source": str(PROFILE_PREPROCESSOR_PATH),
            "input_count": int(metadata.get("n_applicants", 1)),
            "transformed_count": int(metadata.get("n_features_out", len(names))),
            "sample_features": sample,
            "sparse": sparse,
            "anomaly_flags": metadata.get("days_employed_anomaly_flags", []),
        }
