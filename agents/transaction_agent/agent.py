
"""Transaction Agent: evaluates monthly credit-card history with the trained GRU."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from agents.transaction_agent.config import (
    EVALUATION_REPORT_PATH,
    MODEL_PATH,
    PREPROCESSING_CONFIG_PATH,
    RECORDED_EVALUATION_SUMMARY,
    SCALER_PATH,
    get_selected_threshold,
    load_evaluation_report,
)
from agents.transaction_agent.model import TransactionGRUModel
from agents.transaction_agent.preprocessing import TransactionInput, TransactionPreprocessor


class TransactionAgent:
    """Analyzes an applicant's credit-card transaction history using the trained GRU.

    Responsibilities:
    1. Accept raw ``credit_card_balance.csv`` rows or pre-aggregated monthly records.
    2. Handle applicants with no credit-card history honestly (``status='no_history'``).
    3. Apply the saved preprocessing pipeline (median imputation, signed log1p, RobustScaler).
    4. Load the pre-trained GRU model (``transaction_gru_best.keras``) without retraining.
    5. Classify default risk using the validation-selected threshold (0.6220235).
    6. Return structured prediction results for downstream agents.
    """

    def __init__(
        self,
        model_path: Path | str = MODEL_PATH,
        scaler_path: Path | str = SCALER_PATH,
        config_path: Path | str = PREPROCESSING_CONFIG_PATH,
        evaluation_report_path: Path | str = EVALUATION_REPORT_PATH,
        threshold: Optional[float] = None,
    ) -> None:
        self.preprocessor = TransactionPreprocessor(
            config_path=config_path,
            scaler_path=scaler_path,
        )
        self.model = TransactionGRUModel(model_path=model_path)
        self.evaluation_report_path = Path(evaluation_report_path)
        self.threshold = (
            float(threshold)
            if threshold is not None
            else get_selected_threshold(self.evaluation_report_path)
        )

    def get_evaluation_summary(self) -> Dict[str, Any]:
        """Return the local evaluation JSON if present, else the recorded notebook metrics."""
        local_report = load_evaluation_report(self.evaluation_report_path)
        if local_report is not None:
            return {"source": str(self.evaluation_report_path), "report": local_report}
        return {
            "source": "recorded_notebook_metrics_local_json_missing",
            "report": RECORDED_EVALUATION_SUMMARY,
        }

    def prepare_input(
        self,
        records: TransactionInput,
        applicant_id: Optional[int] = None,
    ):
        """Run exact preprocessing and return ``(sequence, metadata)`` without calling the GRU."""
        return self.preprocessor.prepare_sequence(records, applicant_id=applicant_id)

    def predict(
        self,
        records: TransactionInput,
        applicant_id: Optional[int] = None,
        raise_on_missing_model: bool = True,
    ) -> Dict[str, Any]:
        """Evaluate an applicant's transaction history and return structured risk output."""
        sequence, metadata = self.prepare_input(records, applicant_id=applicant_id)

        if not metadata["has_history"] or sequence is None:
            return {
                "agent": "transaction_agent",
                "status": "no_history",
                "applicant_id": applicant_id,
                "has_history": False,
                "sequence_length": 0,
                "default_probability": None,
                "threshold": self.threshold,
                "predicted_class": None,
                "risk_label": "No credit-card history",
                "history_summary": metadata["history_summary"],
                "model_info": {
                    "model_path": str(self.model.model_path),
                    "model_available_locally": self.model.is_available_locally,
                },
            }

        try:
            prob = float(self.model.predict_proba(sequence)[0])
        except (FileNotFoundError, ImportError) as exc:
            if raise_on_missing_model:
                raise
            return {
                "agent": "transaction_agent",
                "status": "model_unavailable",
                "applicant_id": applicant_id,
                "has_history": True,
                "sequence_length": metadata["sequence_length"],
                "default_probability": None,
                "threshold": self.threshold,
                "predicted_class": None,
                "risk_label": "Model unavailable",
                "history_summary": metadata["history_summary"],
                "model_info": {
                    "model_path": str(self.model.model_path),
                    "model_available_locally": self.model.is_available_locally,
                    "error": str(exc),
                },
            }

        predicted_class = int(prob >= self.threshold)
        risk_label = (
            "Payment difficulties" if predicted_class == 1 else "No payment difficulties"
        )
        return {
            "agent": "transaction_agent",
            "status": "predicted",
            "applicant_id": applicant_id,
            "has_history": True,
            "sequence_length": metadata["sequence_length"],
            "default_probability": prob,
            "threshold": self.threshold,
            "predicted_class": predicted_class,
            "risk_label": risk_label,
            "history_summary": metadata["history_summary"],
            "model_info": {
                "model_path": str(self.model.model_path),
                "model_available_locally": self.model.is_available_locally,
            },
        }
