"""Decision Agent: combines Profile and Transaction upstream scores into a final credit decision.

The Decision Agent is the final layer of the multi-agent credit-risk pipeline.
It receives pre-computed ``profile_default_probability`` (from the Profile Agent's
Random Forest) and ``transaction_default_probability`` (from the Transaction Agent's
GRU), merges them with the ``has_transaction_history`` flag, and feeds all three
through the trained Logistic Regression ``Pipeline`` to produce a final binary
default prediction and associated risk label.

Inference API
-------------
Single applicant::

    agent = DecisionAgent()
    result = agent.predict(
        applicant_id=12345,
        profile_default_probability=0.12,
        transaction_default_probability=0.08,
        has_transaction_history=True,
    )

Batch::

    records = [
        {"applicant_id": 1, "profile_default_probability": 0.3,
         "transaction_default_probability": None, "has_transaction_history": False},
        {"applicant_id": 2, "profile_default_probability": 0.05,
         "transaction_default_probability": 0.02, "has_transaction_history": True},
    ]
    results = agent.predict_batch(records)
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from agents.decision_agent.config import (
    decision_artifact_paths,
    get_selected_threshold,
    load_config,
    load_test_metrics,
    load_validation_metrics,
)
from agents.decision_agent.model import DecisionLogisticModel


# ---------------------------------------------------------------------------
# Input validation helpers
# ---------------------------------------------------------------------------


def _validate_probability(value: Any, name: str) -> float:
    """Validate that *value* is a finite float in [0, 1].

    Parameters
    ----------
    value:
        The raw probability value to validate.
    name:
        Human-readable field name for error messages.

    Returns
    -------
    float

    Raises
    ------
    ValueError
        If *value* is not a finite number in ``[0, 1]``.
    TypeError
        If *value* cannot be coerced to a float.
    """
    try:
        prob = float(value)
    except (TypeError, ValueError) as exc:
        raise TypeError(
            f"DecisionAgent: '{name}' must be numeric, got {type(value).__name__!r}."
        ) from exc
    if not math.isfinite(prob):
        raise ValueError(
            f"DecisionAgent: '{name}' must be finite, got {prob!r}."
        )
    if prob < 0.0 or prob > 1.0:
        raise ValueError(
            f"DecisionAgent: '{name}' must be in [0, 1], got {prob!r}."
        )
    return prob


def _is_numeric_nan(value: Any) -> bool:
    """Return True when *value* is a numeric NaN.

    ``None`` and strings (including ``"nan"``) are deliberately rejected so that
    only genuine numeric NaN representations are accepted for applicants without
    transaction history.
    """
    if value is None or isinstance(value, (str, bytes)):
        return False
    try:
        return bool(math.isnan(value))
    except (TypeError, ValueError):
        return False


def _validate_has_history(value: Any) -> bool:
    """Validate and coerce *value* to bool.

    Accepts only booleans or integer values ``0`` and ``1``.  Other integers
    (for example ``2`` or ``-1``) are rejected.
    """
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        int_value = int(value)
        if int_value not in (0, 1):
            raise ValueError(
                "DecisionAgent: 'has_transaction_history' must be a boolean or "
                f"0/1, got {int_value!r}."
            )
        return bool(int_value)
    raise TypeError(
        "DecisionAgent: 'has_transaction_history' must be bool or int 0/1, "
        f"got {type(value).__name__!r}."
    )


def _validate_inputs(
    profile_default_probability: Any,
    transaction_default_probability: Any,
    has_transaction_history: Any,
) -> tuple[float, Optional[float], bool]:
    """Validate and coerce agent inputs.  Return validated (profile_prob, tx_prob, has_hist).

    Rules
    -----
    * ``profile_default_probability`` must be a finite float in [0, 1].
    * ``has_transaction_history`` must be a boolean or integer ``0`` / ``1``.
    * If ``has_transaction_history is True``:
        ``transaction_default_probability`` must be a finite float in [0, 1].
        It must NOT be None / NaN.
    * If ``has_transaction_history is False``:
        ``transaction_default_probability`` must be None or a numeric NaN.
        It must NOT be a valid probability (would indicate mismatched inputs).

    Raises
    ------
    ValueError, TypeError – on any constraint violation.
    """
    profile_prob = _validate_probability(profile_default_probability, "profile_default_probability")
    has_hist = _validate_has_history(has_transaction_history)

    if has_hist:
        # Transaction probability is required
        if transaction_default_probability is None or _is_numeric_nan(
            transaction_default_probability
        ):
            raise ValueError(
                "DecisionAgent: 'has_transaction_history' is True but "
                "'transaction_default_probability' is None / NaN. "
                "Provide the Transaction Agent's output probability when history is available."
            )
        tx_prob: Optional[float] = _validate_probability(
            transaction_default_probability, "transaction_default_probability"
        )
    else:
        # Transaction probability must be absent
        if transaction_default_probability is None or _is_numeric_nan(
            transaction_default_probability
        ):
            tx_prob = None
        else:
            raise ValueError(
                "DecisionAgent: 'has_transaction_history' is False but "
                f"'transaction_default_probability' is {transaction_default_probability!r}. "
                "Pass None (or NaN) for applicants with no transaction history."
            )

    return profile_prob, tx_prob, has_hist


# ---------------------------------------------------------------------------
# Decision Agent class
# ---------------------------------------------------------------------------


class DecisionAgent:
    """Final-layer agent that fuses Profile and Transaction Agent scores.

    Parameters
    ----------
    pipeline_path:
        Path to the trained ``decision_agent_pipeline.joblib`` artifact.  If
        ``None``, resolved from the selected artifact root.
    config_path:
        Path to ``decision_agent_config.json`` (threshold, feature list, etc.).
        If ``None``, resolved from the selected artifact root.
    validation_metrics_path:
        Path to ``decision_validation_metrics.json``.  If ``None``, resolved
        from the selected artifact root.
    test_metrics_path:
        Path to ``decision_test_metrics.json``.  If ``None``, resolved from the
        selected artifact root.
    threshold:
        Classification threshold to use.  If ``None``, the threshold stored in
        ``config_path`` is loaded at construction time, falling back to 0.5 if
        the config file is not yet present on disk (i.e. before Colab execution).
    model_dir:
        Optional explicit ``models/decision_agent`` directory.  When ``None``,
        the root is resolved from the ``DECISION_AGENT_PROJECT_ROOT``
        environment variable, falling back to the repository-relative default.
        Explicit path arguments above override only their own artifact; every
        remaining path is resolved from this directory.
    """

    def __init__(
        self,
        pipeline_path: Path | str | None = None,
        config_path: Path | str | None = None,
        validation_metrics_path: Path | str | None = None,
        test_metrics_path: Path | str | None = None,
        threshold: Optional[float] = None,
        model_dir: Path | str | None = None,
    ) -> None:
        paths = decision_artifact_paths(model_dir)
        resolved_pipeline_path = (
            Path(pipeline_path) if pipeline_path is not None else paths["pipeline"]
        )
        self.model = DecisionLogisticModel(pipeline_path=resolved_pipeline_path)
        self.config_path = (
            Path(config_path) if config_path is not None else paths["config"]
        )
        self.validation_metrics_path = (
            Path(validation_metrics_path)
            if validation_metrics_path is not None
            else paths["validation_metrics"]
        )
        self.test_metrics_path = (
            Path(test_metrics_path)
            if test_metrics_path is not None
            else paths["test_metrics"]
        )
        self.threshold: float = _validate_probability(
            threshold if threshold is not None else get_selected_threshold(self.config_path),
            "threshold",
        )

    # ------------------------------------------------------------------
    # Evaluation summary
    # ------------------------------------------------------------------

    def get_evaluation_summary(self) -> Dict[str, Any]:
        """Return locally saved model config and validation/test metrics if present."""
        return {
            "model_config": load_config(self.config_path),
            "validation_metrics": load_validation_metrics(self.validation_metrics_path),
            "test_metrics": load_test_metrics(self.test_metrics_path),
        }

    # ------------------------------------------------------------------
    # Risk label helper
    # ------------------------------------------------------------------

    @staticmethod
    def _risk_label(predicted_class: int) -> str:
        return "High risk" if predicted_class == 1 else "Low risk"

    # ------------------------------------------------------------------
    # Batch prediction (core)
    # ------------------------------------------------------------------

    def predict_batch(
        self,
        records: List[Dict[str, Any]],
        threshold: Optional[float] = None,
        raise_on_missing_model: bool = True,
    ) -> List[Dict[str, Any]]:
        """Predict default risk for a list of applicant records.

        Parameters
        ----------
        records:
            List of dicts, each with keys:
            - ``applicant_id``                – int or None (optional)
            - ``profile_default_probability`` – float in [0, 1]
            - ``transaction_default_probability`` – float in [0, 1] or None/NaN
            - ``has_transaction_history``    – bool / int {0, 1}
        threshold:
            Override the instance threshold for this call.
        raise_on_missing_model:
            If True (default) raise ``FileNotFoundError`` when the pipeline artifact
            is not present.  If False return status ``'model_unavailable'`` for all
            records.

        Returns
        -------
        List of prediction dicts (one per record).  See :meth:`predict` for the
        output schema.
        """
        used_threshold = _validate_probability(
            self.threshold if threshold is None else threshold, "threshold"
        )

        if not records:
            return []

        # ----- Check model availability first -----
        if not self.model.is_available_locally:
            if raise_on_missing_model:
                raise FileNotFoundError(
                    f"Trained Decision Agent pipeline not found at "
                    f"'{self.model.pipeline_path}'. "
                    "Execute the Colab notebook Sections 14–24 to train and save the model."
                )
            return [
                self._unavailable_result(rec, used_threshold)
                for rec in records
            ]

        # ----- Validate inputs -----
        validated = []
        errors = []
        for i, rec in enumerate(records):
            try:
                profile_prob, tx_prob, has_hist = _validate_inputs(
                    rec.get("profile_default_probability"),
                    rec.get("transaction_default_probability"),
                    rec.get("has_transaction_history"),
                )
                validated.append(
                    (rec.get("applicant_id"), profile_prob, tx_prob, has_hist, None)
                )
            except (ValueError, TypeError) as exc:
                validated.append(
                    (rec.get("applicant_id"), None, None, None, str(exc))
                )
                errors.append(i)

        # ----- Build feature matrix for valid records -----
        probs: Optional[np.ndarray] = None
        valid_indices = [i for i, v in enumerate(validated) if v[4] is None]
        if valid_indices:
            feature_rows = []
            for i in valid_indices:
                _, p_prob, tx_prob, has_hist, _ = validated[i]
                tx_val = tx_prob if tx_prob is not None else np.nan
                feature_rows.append([p_prob, tx_val, float(has_hist)])
            X = np.array(feature_rows, dtype=np.float64)

            try:
                probs = self.model.predict_proba(X)
            except FileNotFoundError as exc:
                if raise_on_missing_model:
                    raise
                probs = None

        # ----- Assemble results -----
        results: List[Dict[str, Any]] = []
        valid_prob_iter = iter(probs.tolist()) if (valid_indices and probs is not None) else iter([])

        for i, entry in enumerate(validated):
            app_id, p_prob, tx_prob, has_hist, error_msg = entry

            if error_msg is not None:
                results.append(
                    self._invalid_input_result(app_id, used_threshold, error_msg)
                )
            elif probs is None:
                results.append(self._unavailable_result(records[i], used_threshold))
            else:
                default_prob = next(valid_prob_iter)
                predicted_class = int(default_prob >= used_threshold)
                results.append(
                    {
                        "agent": "decision_agent",
                        "status": "predicted",
                        "applicant_id": app_id,
                        "default_probability": default_prob,
                        "threshold": used_threshold,
                        "predicted_class": predicted_class,
                        "risk_label": self._risk_label(predicted_class),
                        "has_transaction_history": bool(has_hist),
                        "metadata": {
                            "profile_default_probability": p_prob,
                            "transaction_default_probability": tx_prob,
                            "model_available_locally": self.model.is_available_locally,
                        },
                    }
                )
        return results

    # ------------------------------------------------------------------
    # Single-applicant prediction
    # ------------------------------------------------------------------

    def predict(
        self,
        profile_default_probability: float,
        transaction_default_probability: Optional[float],
        has_transaction_history: bool,
        applicant_id: Optional[int] = None,
        threshold: Optional[float] = None,
        raise_on_missing_model: bool = True,
    ) -> Dict[str, Any]:
        """Predict default risk for a single applicant.

        Parameters
        ----------
        profile_default_probability:
            Default probability from the Profile Agent (float in [0, 1]).
        transaction_default_probability:
            Default probability from the Transaction Agent (float in [0, 1]), or
            ``None`` / ``float('nan')`` if the applicant has no transaction history.
        has_transaction_history:
            Whether the applicant has transaction history ({True, False} / {1, 0}).
        applicant_id:
            Optional ``SK_ID_CURR`` identifier for logging and tracing.
        threshold:
            Override the instance threshold for this call.
        raise_on_missing_model:
            If True (default) raise on missing model; if False return
            ``'model_unavailable'`` status.

        Returns
        -------
        Dict with keys::

            {
                "agent":                      "decision_agent",
                "status":                     "predicted" | "model_unavailable" | "invalid_input",
                "applicant_id":               int | None,
                "default_probability":        float | None,
                "threshold":                  float,
                "predicted_class":            int | None,  # 0 or 1
                "risk_label":                 "High risk" | "Low risk" | str,
                "has_transaction_history":    bool,
                "metadata": {
                    "profile_default_probability":      float | None,
                    "transaction_default_probability":  float | None,
                    "model_available_locally":          bool,
                },
            }

        Raises
        ------
        ValueError
            If input probabilities are out of range, NaN where not expected, or
            ``has_transaction_history`` is inconsistent with ``transaction_default_probability``.
        FileNotFoundError
            If the model pipeline is not on disk and ``raise_on_missing_model=True``.
        """
        record = {
            "applicant_id": applicant_id,
            "profile_default_probability": profile_default_probability,
            "transaction_default_probability": transaction_default_probability,
            "has_transaction_history": has_transaction_history,
        }
        results = self.predict_batch(
            [record],
            threshold=threshold,
            raise_on_missing_model=raise_on_missing_model,
        )
        result = results[0]
        if applicant_id is not None:
            result["applicant_id"] = int(applicant_id)
        return result

    # ------------------------------------------------------------------
    # Private helpers for non-predicted results
    # ------------------------------------------------------------------

    def _unavailable_result(
        self,
        rec: Dict[str, Any],
        threshold: float,
    ) -> Dict[str, Any]:
        return {
            "agent": "decision_agent",
            "status": "model_unavailable",
            "applicant_id": rec.get("applicant_id"),
            "default_probability": None,
            "threshold": threshold,
            "predicted_class": None,
            "risk_label": "Model unavailable",
            "has_transaction_history": bool(rec.get("has_transaction_history", False)),
            "metadata": {
                "profile_default_probability": rec.get("profile_default_probability"),
                "transaction_default_probability": rec.get("transaction_default_probability"),
                "model_available_locally": self.model.is_available_locally,
            },
        }

    @staticmethod
    def _invalid_input_result(
        applicant_id: Optional[int],
        threshold: float,
        error_msg: str,
    ) -> Dict[str, Any]:
        return {
            "agent": "decision_agent",
            "status": "invalid_input",
            "applicant_id": applicant_id,
            "default_probability": None,
            "threshold": threshold,
            "predicted_class": None,
            "risk_label": "Invalid input",
            "has_transaction_history": None,
            "error": error_msg,
            "metadata": {
                "profile_default_probability": None,
                "transaction_default_probability": None,
                "model_available_locally": None,
            },
        }
