"""Configuration and artifact path definitions for the Transaction Agent."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from src.common.config import TRANSACTION_MODEL_DIR

AGENT_DIR = Path(__file__).resolve().parent
PROMPTS_DIR = AGENT_DIR / "prompts"
DEFAULT_PROMPT_PATH = PROMPTS_DIR / "transaction_analysis.txt"

MODEL_DIR = TRANSACTION_MODEL_DIR
MODEL_PATH = MODEL_DIR / "transaction_gru_best.keras"
SCALER_PATH = MODEL_DIR / "transaction_robust_scaler.joblib"
PREPROCESSING_CONFIG_PATH = MODEL_DIR / "transaction_preprocessing_config.json"
SPLIT_IDS_PATH = MODEL_DIR / "transaction_split_ids.npz"
EVALUATION_REPORT_PATH = MODEL_DIR / "transaction_agent_final_evaluation.json"

GDRIVE_FINAL_DIR = "/content/drive/MyDrive/credit_risk_project/models/final/transaction_agent"
GDRIVE_PREPROCESSING_DIR = (
    "/content/drive/MyDrive/credit_risk_project/data/processed/transaction_preprocessing"
)
GDRIVE_CHECKPOINTS_DIR = (
    "/content/drive/MyDrive/credit_risk_project/models/trained/transaction_gru_checkpoints"
)

PADDING_VALUE: float = -999.0
DEFAULT_MAX_SEQUENCE_LENGTH: int = 96
DEFAULT_THRESHOLD: float = 0.6220235228538513

CONTRACT_STATUS_CATEGORIES = [
    "Active",
    "Approved",
    "Completed",
    "Demand",
    "Refused",
    "Sent proposal",
    "Signed",
]

RAW_SELECTED_FEATURES = [
    "AMT_BALANCE",
    "AMT_CREDIT_LIMIT_ACTUAL",
    "AMT_RECEIVABLE_PRINCIPAL",
    "AMT_DRAWINGS_CURRENT",
    "AMT_DRAWINGS_ATM_CURRENT",
    "AMT_DRAWINGS_OTHER_CURRENT",
    "AMT_DRAWINGS_POS_CURRENT",
    "AMT_INST_MIN_REGULARITY",
    "AMT_PAYMENT_CURRENT",
    "AMT_PAYMENT_TOTAL_CURRENT",
    "CNT_DRAWINGS_CURRENT",
    "CNT_DRAWINGS_ATM_CURRENT",
    "CNT_DRAWINGS_OTHER_CURRENT",
    "CNT_DRAWINGS_POS_CURRENT",
    "CNT_INSTALMENT_MATURE_CUM",
    "NAME_CONTRACT_STATUS",
    "SK_DPD",
    "SK_DPD_DEF",
]

DRAWING_FILL_ZERO_FEATURES = [
    "AMT_DRAWINGS_ATM_CURRENT",
    "AMT_DRAWINGS_OTHER_CURRENT",
    "AMT_DRAWINGS_POS_CURRENT",
    "CNT_DRAWINGS_ATM_CURRENT",
    "CNT_DRAWINGS_OTHER_CURRENT",
    "CNT_DRAWINGS_POS_CURRENT",
]

INSTALLMENT_IMPUTATION_FEATURES = [
    "AMT_INST_MIN_REGULARITY",
    "CNT_INSTALMENT_MATURE_CUM",
]

SUM_AGG_FEATURES = [
    "AMT_BALANCE",
    "AMT_CREDIT_LIMIT_ACTUAL",
    "AMT_RECEIVABLE_PRINCIPAL",
    "AMT_DRAWINGS_CURRENT",
    "AMT_DRAWINGS_ATM_CURRENT",
    "AMT_DRAWINGS_OTHER_CURRENT",
    "AMT_DRAWINGS_POS_CURRENT",
    "AMT_PAYMENT_CURRENT",
    "AMT_PAYMENT_TOTAL_CURRENT",
    "CNT_DRAWINGS_CURRENT",
    "CNT_DRAWINGS_ATM_CURRENT",
    "CNT_DRAWINGS_OTHER_CURRENT",
    "CNT_DRAWINGS_POS_CURRENT",
]

SUM_MIN_COUNT_1_FEATURES = [
    "AMT_INST_MIN_REGULARITY",
    "CNT_INSTALMENT_MATURE_CUM",
]

MAX_AGG_FEATURES = [
    "SK_DPD",
    "SK_DPD_DEF",
    "AMT_INST_MIN_REGULARITY_MISSING",
    "CNT_INSTALMENT_MATURE_CUM_MISSING",
    "STATUS_Active",
    "STATUS_Approved",
    "STATUS_Completed",
    "STATUS_Demand",
    "STATUS_Refused",
    "STATUS_Sent proposal",
    "STATUS_Signed",
]

# Metrics recorded in agents/transaction_agent/notebooks/03_rnn_transactions.ipynb (Cells 78-84) and HANDOFF.md.
# Used for reference when transaction_agent_final_evaluation.json is not stored locally.
RECORDED_EVALUATION_SUMMARY: Dict[str, Any] = {
    "agent": "Transaction Agent",
    "model": "GRU",
    "selected_model": "original_model",
    "best_checkpoint": "transaction_gru_best.keras",
    "best_validation_epoch": 17,
    "validation": {
        "pr_auc": 0.17044687271118164,
        "roc_auc": 0.6742,
        "optimal_threshold": DEFAULT_THRESHOLD,
        "f1_score": 0.2618834080270095,
        "precision": 0.19774266365688487,
        "recall": 0.38761061946902653,
    },
    "test": {
        "number_of_applicants": 13036,
        "threshold": DEFAULT_THRESHOLD,
        "metrics_at_default_0_5": {
            "loss": 0.6376,
            "pr_auc": 0.17675551772117615,
            "roc_auc": 0.6619261503219604,
            "precision": 0.1645,
            "recall": 0.5035,
        },
        "metrics_at_selected_threshold": {
            "accuracy": 0.8122890457195459,
            "f1_score": 0.25870948197515903,
            "default_class_precision": 0.1967,
            "default_class_recall": 0.3779,
            "confusion_matrix": [[10162, 1744], [703, 427]],
        },
    },
}


def load_preprocessing_config(
    config_path: Path | str = PREPROCESSING_CONFIG_PATH,
) -> Dict[str, Any]:
    """Load the saved preprocessing configuration JSON."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Preprocessing config not found at '{path}'. "
            f"Expected from Google Drive: {GDRIVE_FINAL_DIR}/transaction_preprocessing_config.json"
        )
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_evaluation_report(
    report_path: Path | str = EVALUATION_REPORT_PATH,
) -> Optional[Dict[str, Any]]:
    """Load the saved evaluation JSON if available locally, else return None."""
    path = Path(report_path)
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def get_selected_threshold(
    report_path: Path | str = EVALUATION_REPORT_PATH,
) -> float:
    """Return the validation-selected classification threshold."""
    report = load_evaluation_report(report_path)
    if report is not None:
        if "test" in report and "threshold" in report["test"]:
            return float(report["test"]["threshold"])
        if "selected_threshold" in report:
            return float(report["selected_threshold"])
    return DEFAULT_THRESHOLD
