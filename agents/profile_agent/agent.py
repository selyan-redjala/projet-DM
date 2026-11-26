"""Profile Agent: evaluates applicant socio-professional and financial profile risk."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from agents.profile_agent.config import (
    MODEL_CONFIG_PATH,
    MODEL_PATH,
    PREPROCESSING_SUMMARY_PATH,
    PREPROCESSOR_PATH,
    TEST_METRICS_PATH,
    VALIDATION_METRICS_PATH,
    get_selected_threshold,
    load_model_config,
    load_test_metrics,
    load_validation_metrics,
)
from agents.profile_agent.model import ProfileRandomForestModel
from agents.profile_agent.preprocessing import ProfileInput, ProfilePreprocessor


class ProfileAgent:
    """Analyzes tabular applicant profile data using the trained Random Forest classifier."""

    def __init__(
        self,
        model_path: Path | str = MODEL_PATH,
        preprocessor_path: Path | str = PREPROCESSOR_PATH,
        preprocessing_summary_path: Path | str = PREPROCESSING_SUMMARY_PATH,
        model_config_path: Path | str = MODEL_CONFIG_PATH,
        validation_metrics_path: Path | str = VALIDATION_METRICS_PATH,
        test_metrics_path: Path | str = TEST_METRICS_PATH,
        threshold: Optional[float] = None,
    ) -> None:
        self.preprocessor = ProfilePreprocessor(
            preprocessor_path=preprocessor_path,
            summary_path=preprocessing_summary_path,
        )
        self.model = ProfileRandomForestModel(model_path=model_path)
        self.model_config_path = Path(model_config_path)
        self.validation_metrics_path = Path(validation_metrics_path)
        self.test_metrics_path = Path(test_metrics_path)
        self.threshold = (
            float(threshold)
            if threshold is not None
            else get_selected_threshold(self.model_config_path)
        )

    def get_evaluation_summary(self) -> Dict[str, Any]:
        """Return locally saved model config and validation/test metrics if present."""
        return {
            "model_config": load_model_config(self.model_config_path),
            "validation_metrics": load_validation_metrics(self.validation_metrics_path),
            "test_metrics": load_test_metrics(self.test_metrics_path),
        }

    def prepare_input(
        self,
        records: ProfileInput,
        applicant_id: Optional[int] = None,
    ):
        """Run exact feature preparation and preprocessing without calling the model."""
        return self.preprocessor.transform(records, applicant_id=applicant_id)

    @staticmethod
    def _risk_label(predicted_class: int) -> str:
        return "High risk" if predicted_class == 1 else "Low risk"

    def predict_batch(
        self,
        records: ProfileInput,
        threshold: Optional[float] = None,
        raise_on_missing_model: bool = True,
    ) -> List[Dict[str, Any]]:
        """Evaluate one or more applicants and return a list of structured risk dicts."""
        used_threshold = self.threshold if threshold is None else float(threshold)
        transformed, metadata = self.preprocessor.transform(records)
        applicant_ids = metadata["applicant_ids"]
        anomaly_flags = metadata["days_employed_anomaly_flags"]

        try:
            probs = self.model.predict_proba(transformed)
        except FileNotFoundError as exc:
            if raise_on_missing_model:
                raise
            return [
                {
                    "agent": "profile_agent",
                    "status": "model_unavailable",
                    "applicant_id": app_id,
                    "default_probability": None,
                    "threshold": used_threshold,
                    "predicted_class": None,
                    "risk_label": "Model unavailable",
                    "error": str(exc),
                    "metadata": {
                        "n_features_out": metadata["n_features_out"],
                        "days_employed_anomaly": bool(anomaly_flag),
                        "model_available_locally": self.model.is_available_locally,
                    },
                }
                for app_id, anomaly_flag in zip(applicant_ids, anomaly_flags)
            ]

        results: List[Dict[str, Any]] = []
        for app_id, prob, anomaly_flag in zip(applicant_ids, probs.tolist(), anomaly_flags):
            prob_float = float(prob)
            predicted_class = int(prob_float >= used_threshold)
            results.append(
                {
                    "agent": "profile_agent",
                    "status": "predicted",
                    "applicant_id": app_id,
                    "default_probability": prob_float,
                    "threshold": used_threshold,
                    "predicted_class": predicted_class,
                    "risk_label": self._risk_label(predicted_class),
                    "metadata": {
                        "n_features_out": metadata["n_features_out"],
                        "days_employed_anomaly": bool(anomaly_flag),
                        "model_available_locally": self.model.is_available_locally,
                    },
                }
            )
        return results

    def predict(
        self,
        records: ProfileInput,
        applicant_id: Optional[int] = None,
        threshold: Optional[float] = None,
        raise_on_missing_model: bool = True,
    ) -> Dict[str, Any]:
        """Evaluate a single applicant profile and return a structured risk dictionary."""
        if not isinstance(records, Mapping):
            raw_df = self.preprocessor.coerce_dataframe(records)
            if len(raw_df) != 1:
                raise ValueError(
                    f"predict() expects a single applicant (1 row), got {len(raw_df)} rows. "
                    "Use predict_batch() for multiple applicants."
                )

        batch_results = self.predict_batch(
            records,
            threshold=threshold,
            raise_on_missing_model=raise_on_missing_model,
        )
        result = batch_results[0]
        if applicant_id is not None:
            result["applicant_id"] = int(applicant_id)
        return result
