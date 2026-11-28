"""Read-only catalog of real schemas, artifacts and saved evaluation evidence.

Every value returned here comes from a saved artifact or from the training split
of the local datasets. TARGET is never read and no metric is recomputed.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

import joblib
import numpy as np
import pandas as pd

from agents.decision_agent.config import (
    CONFIG_PATH as DECISION_CONFIG_PATH,
    DECISION_FEATURES,
    EXCLUDED_COLUMNS as DECISION_EXCLUDED,
    PREPROCESSING_SUMMARY_PATH as DECISION_PREPROCESSING_PATH,
    PIPELINE_PATH as DECISION_PIPELINE_PATH,
    TEST_METRICS_PATH as DECISION_TEST_PATH,
    VALIDATION_METRICS_PATH as DECISION_VALIDATION_PATH,
)
from agents.profile_agent.config import (
    FEATURE_IMPORTANCE_PATH,
    MODEL_CONFIG_PATH as PROFILE_CONFIG_PATH,
    MODEL_PATH as PROFILE_MODEL_PATH,
    PREPROCESSING_SUMMARY_PATH as PROFILE_SUMMARY_PATH,
    PREPROCESSOR_PATH as PROFILE_PREPROCESSOR_PATH,
    SPLIT_IDS_PATH as PROFILE_SPLIT_PATH,
    TEST_METRICS_PATH as PROFILE_TEST_PATH,
    VALIDATION_METRICS_PATH as PROFILE_VALIDATION_PATH,
)
from agents.transaction_agent.config import (
    CONTRACT_STATUS_CATEGORIES,
    EVALUATION_REPORT_PATH as TRANSACTION_EVAL_PATH,
    PADDING_VALUE,
    PREPROCESSING_CONFIG_PATH as TRANSACTION_CONFIG_PATH,
    SCALER_PATH as TRANSACTION_SCALER_PATH,
    SPLIT_IDS_PATH as TRANSACTION_SPLIT_PATH,
)
from src.common.config import DATA_DIR, PROJECT_ROOT

APPLICATION_CSV = DATA_DIR / "raw" / "application_train.csv"
MONTHLY_PARQUET = DATA_DIR / "processed" / "credit_card_monthly.parquet"
DESCRIPTIONS_CSV = DATA_DIR / "raw" / "HomeCredit_columns_description.csv"
DECISION_THRESHOLD_CURVE = DECISION_PIPELINE_PATH.parent / "decision_validation_threshold_curve.csv"

_CATEGORY_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Identity & family", ("CODE_GENDER", "NAME_FAMILY_STATUS", "CNT_CHILDREN", "NAME_HOUSING_TYPE", "FLAG_OWN_CAR", "FLAG_OWN_REALTY")),
    ("Income & employment", ("AMT_INCOME_TOTAL", "NAME_INCOME_TYPE", "OCCUPATION_TYPE", "DAYS_EMPLOYED", "DAYS_BIRTH", "NAME_EDUCATION_TYPE")),
    ("Credit & loan", ("AMT_CREDIT", "AMT_ANNUITY", "AMT_GOODS_PRICE", "NAME_CONTRACT_TYPE", "DAYS_ID_PUBLISH", "DAYS_LAST_PHONE_CHANGE")),
    ("External scores", ("EXT_SOURCE_",)),
    ("Residence & contact", ("DAYS_REGISTRATION", "REGION_", "CITY_", "RESIDENCE_", "WALKS_", "APARTMENTS_")),
    ("Document flags", ("FLAG_DOCUMENT_", "FLAG_EMAIL", "FLAG_WORK_PHONE", "FLAG_PHONE", "FLAG_MOBIL")),
    ("Social & regional", ("SOCIAL_CIRCLE", "OBS_", "DEF_", "LIVE_", "COMMONAREA_", "NONLIVINGAREA_")),
)

_DESCRIPTIONS: Dict[str, str] = {
    "AMT_INCOME_TOTAL": "Declared total income",
    "AMT_CREDIT": "Credit amount of the loan",
    "AMT_ANNUITY": "Loan annuity",
    "AMT_GOODS_PRICE": "Price of the purchased good",
    "DAYS_BIRTH": "Client age in days (negative, counted from application date)",
    "DAYS_EMPLOYED": "Days employed before application; 365243 is an anomaly sentinel",
    "EXT_SOURCE_1": "External normalized score 1",
    "EXT_SOURCE_2": "External normalized score 2",
    "EXT_SOURCE_3": "External normalized score 3",
    "CODE_GENDER": "Gender code",
    "NAME_CONTRACT_TYPE": "Loan contract type",
    "NAME_EDUCATION_TYPE": "Highest education level",
    "NAME_INCOME_TYPE": "Income source category",
    "NAME_FAMILY_STATUS": "Marital status",
    "CNT_CHILDREN": "Number of children",
    "FLAG_OWN_CAR": "Car ownership flag",
    "FLAG_OWN_REALTY": "Real-estate ownership flag",
}

_TRANSACTION_DESCRIPTIONS: Dict[str, str] = {
    "AMT_BALANCE": "Credit-card balance at month end",
    "AMT_CREDIT_LIMIT_ACTUAL": "Actual credit limit",
    "AMT_RECEIVABLE_PRINCIPAL": "Receivable principal",
    "AMT_DRAWINGS_CURRENT": "Total current drawings",
    "AMT_PAYMENT_CURRENT": "Payment made this month",
    "AMT_PAYMENT_TOTAL_CURRENT": "Total payment this month",
    "AMT_INST_MIN_REGULARITY": "Minimum installment regularity amount",
    "CNT_INSTALMENT_MATURE_CUM": "Cumulative matured installments",
    "SK_DPD": "Days past due",
    "SK_DPD_DEF": "Days past due with tolerance",
    "MONTHS_BALANCE": "Month index relative to observation (negative values are older)",
}


def _load_json(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return payload if isinstance(payload, dict) else None


def _relative(path: Path) -> str:
    """Report a repository-relative artifact name, never a private absolute path."""
    try:
        return path.resolve().relative_to(PROJECT_ROOT).as_posix()
    except (OSError, ValueError):
        return path.name


_DESCRIPTIONS_CACHE: Optional[Dict[str, str]] = None


def _documented_descriptions() -> Dict[str, str]:
    """Load field descriptions shipped with the project dataset documentation."""
    global _DESCRIPTIONS_CACHE
    if _DESCRIPTIONS_CACHE is not None:
        return _DESCRIPTIONS_CACHE
    mapping: Dict[str, str] = {}
    if DESCRIPTIONS_CSV.exists():
        try:
            frame = pd.read_csv(
                DESCRIPTIONS_CSV,
                usecols=["Table", "Row", "Description"],
                encoding="latin-1",
            )
            for row in frame.itertuples(index=False):
                name = str(row.Row)
                if name == "TARGET":
                    continue
                description = str(row.Description).strip()
                if description and description.lower() != "nan":
                    mapping.setdefault(name, description)
        except Exception:
            mapping = {}
    _DESCRIPTIONS_CACHE = mapping
    return mapping


def _description(name: str, fallback: str, source: Mapping[str, str]) -> str:
    documented = source.get(name)
    return documented if documented else _DESCRIPTIONS.get(name, fallback)


def _group_for(name: str, categorical: bool) -> str:
    for group, prefixes in _CATEGORY_GROUPS:
        if any(name.startswith(prefix) or name == prefix for prefix in prefixes):
            return group
    return "Socio-demographic context" if categorical else "Financial behaviour"


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, float) and (np.isnan(value) or np.isinf(value)):
        return None
    return value


class CatalogService:
    """Load schemas and saved evidence with lazy, cached training statistics."""

    def __init__(self) -> None:
        self._profile_stats: Optional[Dict[str, Any]] = None
        self._transaction_stats: Optional[Dict[str, Any]] = None
        self._catalog: Optional[Dict[str, Any]] = None

    # ------------------------------------------------------------------ profile
    def profile_stats(self) -> Dict[str, Any]:
        if self._profile_stats is not None:
            return self._profile_stats
        summary = _load_json(PROFILE_SUMMARY_PATH) or {}
        numeric = list(summary.get("numerical_input_features", []))
        categorical = list(summary.get("categorical_input_features", []))
        medians: Dict[str, Any] = {}
        categories: Dict[str, List[Any]] = {}
        try:
            preprocessor = joblib.load(PROFILE_PREPROCESSOR_PATH)
            num_imputer = preprocessor.named_transformers_["num"].named_steps["imputer"]
            cat_encoder = preprocessor.named_transformers_["cat"].named_steps["encoder"]
            medians = {
                name: _json_safe(value)
                for name, value in zip(num_imputer.feature_names_in_, num_imputer.statistics_)
            }
            categories = {
                name: _json_safe(list(values))
                for name, values in zip(cat_encoder.feature_names_in_, cat_encoder.categories_)
            }
        except Exception:
            pass

        stats: Dict[str, Any] = {
            "source": "preprocessor_statistics",
            "numeric": {name: {"median": medians.get(name)} for name in numeric},
            "categorical": {name: {"categories": categories.get(name, [])} for name in categorical},
        }

        if APPLICATION_CSV.exists() and PROFILE_SPLIT_PATH.exists():
            try:
                split = np.load(PROFILE_SPLIT_PATH, allow_pickle=False)
                train_ids = set(int(v) for v in split["train_ids"].tolist())
                wanted = ["SK_ID_CURR"] + numeric + categorical
                frame = pd.read_csv(APPLICATION_CSV, usecols=lambda col: col in wanted)
                frame = frame[frame["SK_ID_CURR"].isin(train_ids)]
                numeric_stats: Dict[str, Any] = {}
                for name in numeric:
                    derived_median = medians.get(name)
                    if name not in frame.columns:
                        # Derived columns such as DAYS_EMPLOYED_ANOMALY are created by the
                        # fitted pipeline; their training-only median comes from the artifact.
                        numeric_stats[name] = {
                            "median": derived_median,
                            "p05": derived_median,
                            "p25": derived_median,
                            "p50": derived_median,
                            "p75": derived_median,
                            "p95": derived_median,
                            "missing_rate": 0.0,
                            "derived": True,
                        }
                        continue
                    series = pd.to_numeric(frame[name], errors="coerce").replace(365243, np.nan)
                    quantiles = series.quantile([0.05, 0.25, 0.5, 0.75, 0.95])
                    numeric_stats[name] = {
                        "median": float(quantiles.loc[0.5]) if pd.notna(quantiles.loc[0.5]) else derived_median,
                        "p05": _json_safe(quantiles.loc[0.05]),
                        "p25": _json_safe(quantiles.loc[0.25]),
                        "p50": _json_safe(quantiles.loc[0.5]),
                        "p75": _json_safe(quantiles.loc[0.75]),
                        "p95": _json_safe(quantiles.loc[0.95]),
                        "missing_rate": float(series.isna().mean()),
                        "derived": False,
                    }
                categorical_stats: Dict[str, Any] = {}
                for name in categorical:
                    if name not in frame.columns:
                        categorical_stats[name] = {"categories": categories.get(name, []), "probabilities": None, "missing_rate": None}
                        continue
                    series = frame[name].fillna("MISSING").astype(str)
                    counts = series.value_counts(normalize=True).head(12)
                    categorical_stats[name] = {
                        "categories": [str(v) for v in counts.index.tolist()],
                        "probabilities": [float(v) for v in counts.tolist()],
                        "missing_rate": float((frame[name].isna()).mean()),
                    }
                stats = {
                    "source": "training_split_quantiles",
                    "numeric": numeric_stats,
                    "categorical": categorical_stats,
                    "train_rows": int(len(frame)),
                }
            except Exception:
                pass
        self._profile_stats = stats
        return stats

    def profile_schema(self) -> Dict[str, Any]:
        summary = _load_json(PROFILE_SUMMARY_PATH) or {}
        config = _load_json(PROFILE_CONFIG_PATH) or {}
        stats = self.profile_stats()
        documented = _documented_descriptions()
        numeric = list(summary.get("numerical_input_features", []))
        categorical = list(summary.get("categorical_input_features", []))
        features: List[Dict[str, Any]] = []
        for name in numeric:
            detail = stats["numeric"].get(name, {})
            description = (
                "Binary indicator created when DAYS_EMPLOYED equals the 365243 sentinel."
                if name == "DAYS_EMPLOYED_ANOMALY"
                else _description(name, "Description not available in the project data dictionary.", documented)
            )
            features.append(
                {
                    "name": name,
                    "type": "numeric",
                    "group": _group_for(name, False),
                    "description": description,
                    "median": detail.get("median"),
                    "p05": detail.get("p05"),
                    "p25": detail.get("p25"),
                    "p75": detail.get("p75"),
                    "p95": detail.get("p95"),
                    "missing_rate": detail.get("missing_rate"),
                    "derived": bool(detail.get("derived", False)),
                    "warning": "Sentinel 365243 treated as missing by the fitted pipeline." if name == "DAYS_EMPLOYED" else None,
                }
            )
        for name in categorical:
            detail = stats["categorical"].get(name, {})
            features.append(
                {
                    "name": name,
                    "type": "categorical",
                    "group": _group_for(name, True),
                    "description": _description(name, "Description not available in the project data dictionary.", documented),
                    "categories": detail.get("categories", []),
                    "probabilities": detail.get("probabilities"),
                    "missing_rate": detail.get("missing_rate"),
                    "derived": False,
                    "warning": None,
                }
            )
        return {
            "source": stats["source"],
            "input_count": int(summary.get("input_feature_count", len(features))),
            "transformed_count": int(summary.get("transformed_feature_count", 311)),
            "excluded_columns": list(summary.get("excluded_columns", ["SK_ID_CURR", "TARGET"])),
            "preprocessing": _json_safe(summary.get("imputation_and_encoding_strategies", {})),
            "days_employed_special_handling": _json_safe(summary.get("days_employed_special_handling", {})),
            "split_sizes": summary.get("split_sizes", {}),
            "model_type": config.get("model_type"),
            "hyperparameters": config.get("hyperparameters", {}),
            "threshold": config.get("selected_threshold"),
            "threshold_rule": config.get("threshold_selection_rule"),
            "features": features,
        }

    # --------------------------------------------------------------- transaction
    def transaction_stats(self) -> Dict[str, Any]:
        if self._transaction_stats is not None:
            return self._transaction_stats
        config = _load_json(TRANSACTION_CONFIG_PATH) or {}
        center: List[float] = []
        scale: List[float] = []
        try:
            scaler = joblib.load(TRANSACTION_SCALER_PATH)
            center = [float(v) for v in getattr(scaler, "center_", [])]
            scale = [float(v) for v in getattr(scaler, "scale_", [])]
        except Exception:
            pass
        features = list(config.get("feature_columns", []))
        numeric = list(config.get("numerical_features", []))
        stats: Dict[str, Any] = {
            "source": "saved_robust_scaler",
            "numeric": {
                name: {
                    "median": center[i] if i < len(center) else None,
                    "iqr": scale[i] if i < len(scale) else None,
                }
                for i, name in enumerate(numeric)
            },
            "status_probabilities": {},
        }
        if MONTHLY_PARQUET.exists() and TRANSACTION_SPLIT_PATH.exists():
            try:
                split = np.load(TRANSACTION_SPLIT_PATH, allow_pickle=False)
                train_ids = set(int(v) for v in split["train_ids"].tolist())
                status_cols = [f"STATUS_{c}" for c in CONTRACT_STATUS_CATEGORIES]
                frame = pd.read_parquet(MONTHLY_PARQUET, columns=["SK_ID_CURR"] + status_cols)
                frame = frame[frame["SK_ID_CURR"].isin(train_ids)]
                stats["status_probabilities"] = {
                    col: float(frame[col].mean()) for col in status_cols if col in frame.columns
                }
                stats["source"] = "training_split_and_saved_scaler"
                stats["train_rows"] = int(len(frame))
            except Exception:
                pass
        self._transaction_stats = stats
        return stats

    def transaction_schema(self) -> Dict[str, Any]:
        config = _load_json(TRANSACTION_CONFIG_PATH) or {}
        stats = self.transaction_stats()
        documented = _documented_descriptions()
        log_features = set(config.get("log_features", []))
        imputation_features = set(config.get("imputation_features", []))
        binary = set(config.get("binary_features", []))
        features: List[Dict[str, Any]] = []
        for name in config.get("feature_columns", []):
            numeric_detail = stats["numeric"].get(name, {})
            features.append(
                {
                    "name": name,
                    "type": "binary" if name in binary else "numeric",
                    "description": _description(name, "Description not available in the project data dictionary.", documented),
                    "log_transform": name in log_features,
                    "training_imputation": name in imputation_features,
                    "training_median": (config.get("training_medians") or {}).get(name),
                    "robust_center": numeric_detail.get("median"),
                    "robust_iqr": numeric_detail.get("iqr"),
                }
            )
        return {
            "source": stats["source"],
            "features": features,
            "feature_count": len(features),
            "numeric_count": len(config.get("numerical_features", [])),
            "binary_count": len(config.get("binary_features", [])),
            "log_feature_count": len(config.get("log_features", [])),
            "max_sequence_length": int(config.get("max_sequence_length", 96)),
            "padding_value": float(PADDING_VALUE),
            "scaling_method": config.get("scaling_method"),
            "log_transformation": config.get("log_transformation"),
            "imputation_method": config.get("imputation_method"),
            "status_probabilities": stats.get("status_probabilities", {}),
            "threshold": None,
        }

    # ------------------------------------------------------------------ decision
    def decision_schema(self) -> Dict[str, Any]:
        config = _load_json(DECISION_CONFIG_PATH) or {}
        preprocessing = _load_json(DECISION_PREPROCESSING_PATH) or {}
        coefficients: Optional[List[float]] = None
        intercept: Optional[float] = None
        try:
            pipeline = joblib.load(DECISION_PIPELINE_PATH)
            estimator = pipeline.named_steps.get("classifier") or pipeline.steps[-1][1]
            coefficients = [float(v) for v in getattr(estimator, "coef_", np.array([])).ravel()] or None
            if getattr(estimator, "intercept_", None) is not None:
                intercept = float(np.ravel(estimator.intercept_)[0])
        except Exception:
            pass
        return {
            "model_type": config.get("model_type"),
            "feature_order": list(config.get("feature_order", DECISION_FEATURES)),
            "excluded_columns": list(config.get("excluded_columns", DECISION_EXCLUDED)),
            "hyperparameters": config.get("selected_hyperparameters", {}),
            "threshold": config.get("selected_threshold"),
            "threshold_rule": config.get("threshold_selection_rule"),
            "preprocessing": _json_safe(preprocessing),
            "coefficients": coefficients,
            "intercept": intercept,
            "coefficients_available": coefficients is not None,
            "provenance": {
                "training_rows": config.get("training_rows"),
                "validation_rows": config.get("validation_rows"),
                "test_rows": config.get("test_rows"),
                "meta_fingerprint": (config.get("provenance") or {}).get("meta_fingerprint"),
            },
        }

    # -------------------------------------------------------------------- metrics
    def _metric_block(self, label: str, test: Mapping[str, Any], validation: Mapping[str, Any], n_test: int) -> Dict[str, Any]:
        return {
            "label": label,
            "test": _json_safe(dict(test)),
            "validation": _json_safe(dict(validation)),
            "test_applicants": n_test,
        }

    def metrics_detail(self) -> Dict[str, Any]:
        profile_test = _load_json(PROFILE_TEST_PATH) or {}
        profile_val = _load_json(PROFILE_VALIDATION_PATH) or {}
        profile_selected = profile_val.get("selected_model_validation") or {}
        profile_at_threshold = profile_test.get("metrics_at_selected_threshold") or {}
        profile_val_metrics = profile_selected.get("metrics_at_selected_threshold") or {}
        tx_report = _load_json(TRANSACTION_EVAL_PATH) or {}
        tx_test = tx_report.get("test") or {}
        tx_validation = tx_report.get("validation") or {}
        tx_at_threshold = (tx_test.get("classification_report") or {}).get("Payment difficulties") or {}
        decision_test = _load_json(DECISION_TEST_PATH) or {}
        decision_val = _load_json(DECISION_VALIDATION_PATH) or {}

        profile_test_metrics = {
            "n_samples": profile_test.get("number_of_applicants"),
            "positive_count": profile_test.get("positive_count"),
            "positive_rate": (
                float(profile_test["positive_count"]) / float(profile_test["number_of_applicants"])
                if profile_test.get("positive_count") is not None and profile_test.get("number_of_applicants")
                else None
            ),
            "threshold": profile_test.get("threshold"),
            "pr_auc": profile_test.get("test_pr_auc"),
            "roc_auc": profile_test.get("test_roc_auc"),
            "accuracy": profile_at_threshold.get("accuracy"),
            "precision": profile_at_threshold.get("precision"),
            "recall": profile_at_threshold.get("recall"),
            "f1_score": profile_at_threshold.get("f1_score"),
            "confusion_matrix": profile_at_threshold.get("confusion_matrix"),
            "confusion_matrix_labels": profile_at_threshold.get("confusion_matrix_labels", ["non_default_0", "default_1"]),
        }
        profile_validation_metrics = {
            "n_samples": profile_val.get("number_of_applicants"),
            "positive_count": profile_val.get("positive_count"),
            "threshold": profile_selected.get("selected_threshold"),
            "pr_auc": profile_selected.get("val_pr_auc"),
            "roc_auc": profile_selected.get("val_roc_auc"),
            "accuracy": profile_val_metrics.get("accuracy"),
            "precision": profile_val_metrics.get("precision"),
            "recall": profile_val_metrics.get("recall"),
            "f1_score": profile_val_metrics.get("f1_score"),
            "confusion_matrix": profile_val_metrics.get("confusion_matrix"),
        }

        decision_test_metrics = decision_test.get("metrics_at_frozen_threshold") or {}
        decision_validation_metrics = decision_val.get("metrics_at_selected_threshold") or {}
        tx_test_metrics = {
            "n_samples": tx_test.get("number_of_applicants"),
            "positive_count": int(tx_at_threshold.get("support", 0) or 0),
            "positive_rate": (
                float(tx_at_threshold["support"]) / float(tx_test["number_of_applicants"])
                if tx_at_threshold.get("support") is not None
                and tx_test.get("number_of_applicants")
                else None
            ),
            "threshold": tx_test.get("threshold"),
            "pr_auc": (tx_test.get("metrics") or {}).get("pr_auc"),
            "roc_auc": (tx_test.get("metrics") or {}).get("roc_auc"),
            "precision": tx_at_threshold.get("precision"),
            "recall": tx_at_threshold.get("recall"),
            "accuracy": tx_test.get("accuracy"),
            "f1_score": tx_test.get("f1_score"),
            "confusion_matrix": tx_test.get("confusion_matrix"),
            "confusion_matrix_labels": ["non_default_0", "default_1"],
            "precision_at_default_05": (tx_test.get("metrics") or {}).get("precision"),
            "recall_at_default_05": (tx_test.get("metrics") or {}).get("recall"),
        }
        return {
            "profile": self._metric_block(
                "Profile Random Forest",
                profile_test_metrics,
                profile_validation_metrics,
                int(profile_test.get("number_of_applicants", 46127)),
            ),
            "transaction": self._metric_block(
                "Transaction GRU",
                tx_test_metrics,
                {
                    "n_samples": tx_validation.get("n_samples"),
                    "threshold": tx_validation.get("optimal_threshold"),
                    "pr_auc": (tx_report.get("model_selection") or {}).get("original_validation_pr_auc"),
                    "roc_auc": None,
                    "precision": tx_validation.get("precision"),
                    "recall": tx_validation.get("recall"),
                    "f1_score": tx_validation.get("f1_score"),
                },
                int(tx_test.get("number_of_applicants", 13036)),
            ),
            "decision": self._metric_block(
                "Decision Logistic Regression",
                decision_test_metrics,
                decision_validation_metrics,
                int(decision_test_metrics.get("n_samples", 46127)),
            ),
            "decision_at_default_05": _json_safe(decision_test.get("metrics_at_0_5", {})),
            "profile_at_default_05": _json_safe(profile_test.get("metrics_at_default_0_5", {})),
            "baselines": _json_safe(decision_test.get("baselines", {})),
            "notes": {
                "different_populations": "Transaction test uses 13,036 applicants with card history; Profile and Decision use 46,127 applicants. Results are not directly comparable.",
                "class_imbalance": (
                    "Positive class rates differ by test population: Profile and Decision are "
                    f"about {(profile_test_metrics['positive_rate'] or 0) * 100:.2f}%, while "
                    f"Transaction is about {(tx_test_metrics['positive_rate'] or 0) * 100:.2f}%. "
                    "Accuracy alone is misleading."
                    if profile_test_metrics["positive_rate"] is not None
                    and tx_test_metrics["positive_rate"] is not None
                    else "Positive class rates are population-specific; accuracy alone is misleading."
                ),
                "threshold": "Thresholds were selected on validation data only and frozen before test evaluation.",
                "transaction_metric_operating_points": "Transaction precision, recall, F1, accuracy and confusion matrix are the saved values at the frozen threshold. Keras default-threshold precision and recall are reported separately as precision_at_default_05 and recall_at_default_05; AUC metrics are threshold-independent.",
                "curves": "ROC and precision-recall curve points were not saved as artifacts. They are not reconstructed from scalar metrics.",
                "improvement": "Decision Logistic Regression improves modestly over the Profile Random Forest on the same test population; it is not a large gain.",
            },
        }

    def feature_importance(self, limit: int = 60) -> List[Dict[str, Any]]:
        if not FEATURE_IMPORTANCE_PATH.exists():
            return []
        frame = pd.read_csv(FEATURE_IMPORTANCE_PATH)
        frame = frame.sort_values("mdi_importance", ascending=False).head(limit)
        return _json_safe(frame.to_dict(orient="records"))

    def decision_threshold_curve(self, points: int = 240) -> List[Dict[str, Any]]:
        if not DECISION_THRESHOLD_CURVE.exists():
            return []
        frame = pd.read_csv(DECISION_THRESHOLD_CURVE)
        if len(frame) > points:
            step = max(1, len(frame) // points)
            frame = frame.iloc[::step]
        return _json_safe(
            frame[["threshold", "precision", "recall", "f1_score"]].to_dict(orient="records")
        )

    def get_catalog(self) -> Dict[str, Any]:
        if self._catalog is not None:
            return self._catalog
        self._catalog = {
            "profile": self.profile_schema(),
            "transaction": self.transaction_schema(),
            "decision": self.decision_schema(),
            "metrics": self.metrics_detail(),
            "feature_importance": self.feature_importance(),
            "threshold_curve": self.decision_threshold_curve(),
            "sources": {
                "profile_schema": _relative(PROFILE_SUMMARY_PATH),
                "profile_importance": _relative(FEATURE_IMPORTANCE_PATH),
                "transaction_schema": _relative(TRANSACTION_CONFIG_PATH),
                "decision_config": _relative(DECISION_CONFIG_PATH),
                "decision_threshold_curve": _relative(DECISION_THRESHOLD_CURVE),
                "profile_validation": _relative(PROFILE_VALIDATION_PATH),
                "profile_test": _relative(PROFILE_TEST_PATH),
                "transaction_evaluation": _relative(TRANSACTION_EVAL_PATH),
                "decision_validation": _relative(DECISION_VALIDATION_PATH),
                "decision_test": _relative(DECISION_TEST_PATH),
                "profile_model": _relative(PROFILE_MODEL_PATH),
            },
        }
        return self._catalog
