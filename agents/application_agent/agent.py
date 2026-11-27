"""Deterministic intake validation for raw applicant records.

The Application Agent is deliberately non-predictive. It does not estimate credit
risk and never reads the training ``TARGET`` column. Its only job is to turn a raw
Home Credit-shaped application into a clean record that the already-trained
Profile Agent can consume, with an explicit validation audit trail.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from agents.profile_agent.config import (
    DAYS_EMPLOYED_SENTINEL,
    load_preprocessing_summary,
)

AGENT_NAME = "application_agent"

# A small set of fields is necessary for an intelligible assessment. The remaining
# 121 Profile Agent inputs are optional because its fitted imputer handles them.
CORE_REQUIRED_FIELDS: Tuple[str, ...] = (
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "AMT_ANNUITY",
    "CODE_GENDER",
    "NAME_CONTRACT_TYPE",
    "DAYS_BIRTH",
    "DAYS_EMPLOYED",
)

EXCLUDED_FIELDS = frozenset({"TARGET"})


def _is_missing(value: Any) -> bool:
    """Return True for None, empty strings and numeric NaN."""
    if value is None:
        return True
    if isinstance(value, str) and not value.strip():
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    return False


def _python_scalar(value: Any) -> Any:
    """Convert numpy scalars to plain Python values for JSON-friendly output."""
    if hasattr(value, "item") and not isinstance(value, (str, bytes, list, dict, tuple)):
        try:
            return value.item()
        except (ValueError, TypeError):
            return value
    return value


def _coerce_number(value: Any, field: str) -> float:
    """Coerce a numeric-like value and raise a field-specific error on failure."""
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be numeric, got {type(value).__name__}.") from exc
    if not math.isfinite(number):
        raise ValueError(f"{field} must be finite.")
    return number


class ApplicationAgent:
    """Validate and normalize one loan application at a time."""

    def __init__(self, extra_required_fields: Optional[Sequence[str]] = None) -> None:
        self.required_fields = tuple(CORE_REQUIRED_FIELDS) + tuple(extra_required_fields or ())
        summary = load_preprocessing_summary() or {}
        self.numeric_fields: Tuple[str, ...] = tuple(summary.get("numerical_input_features") or ())
        self.categorical_fields: Tuple[str, ...] = tuple(summary.get("categorical_input_features") or ())

    def _known_field(self, field: str) -> bool:
        return field in self.numeric_fields or field in self.categorical_fields

    def validate(
        self,
        record: Mapping[str, Any],
        applicant_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Validate a single raw application record.

        Parameters
        ----------
        record:
            Mapping whose keys follow the Home Credit ``application_train.csv``
            schema. ``TARGET`` is rejected if present.
        applicant_id:
            Optional identifier override. When omitted, ``SK_ID_CURR`` from the
            record is used.

        Returns
        -------
        dict
            ``agent``, ``status``, ``applicant_id``, ``validated_profile_features``,
            ``missing_fields``, ``validation_errors`` and ``warnings``.
        """
        if not isinstance(record, Mapping):
            return self._invalid_result(
                applicant_id,
                {},
                [],
                [f"Application record must be a mapping, got {type(record).__name__}."],
                [],
            )

        errors: List[str] = []
        warnings: List[str] = []
        missing: List[str] = []
        validated: Dict[str, Any] = {}

        for field in EXCLUDED_FIELDS:
            if field in record:
                errors.append(
                    f"{field} is a training label and is not accepted as application input."
                )

        raw_applicant_id = _python_scalar(record.get("SK_ID_CURR"))
        resolved_id: Optional[int] = applicant_id
        if resolved_id is None and not _is_missing(raw_applicant_id):
            try:
                resolved_id = int(float(raw_applicant_id))
            except (TypeError, ValueError):
                errors.append("SK_ID_CURR must be an integer identifier.")

        for field in self.required_fields:
            if _is_missing(record.get(field)):
                missing.append(field)

        for field, raw_value in record.items():
            if field in EXCLUDED_FIELDS or field == "SK_ID_CURR" or _is_missing(raw_value):
                continue

            value = _python_scalar(raw_value)

            if field in self.numeric_fields or field in self.categorical_fields:
                if field in self.categorical_fields:
                    validated[field] = str(value).strip()
                    continue

                if isinstance(value, bool):
                    errors.append(f"{field} must be numeric, got bool.")
                    continue
                try:
                    validated[field] = _coerce_number(value, field)
                except ValueError as exc:
                    errors.append(str(exc))
                    continue

            # Preserve additional non-feature columns for traceability only.
            validated.setdefault(field, value)

        self._check_core_ranges(validated, missing, errors, warnings)

        if "DAYS_EMPLOYED" in validated:
            days_employed = validated["DAYS_EMPLOYED"]
            if days_employed == DAYS_EMPLOYED_SENTINEL:
                warnings.append(
                    "DAYS_EMPLOYED uses the Home Credit not-employed sentinel; "
                    "the Profile Agent's configured anomaly handling will apply."
                )

        if self.numeric_fields:
            optional_missing = [
                field
                for field in self.numeric_fields
                if field not in self.required_fields and field not in validated
            ]
            if optional_missing:
                warnings.append(
                    f"{len(optional_missing)} optional profile features are absent; "
                    "the fitted Profile Agent imputer will handle them."
                )

        n_present = len([field for field in self.required_fields if field in validated])
        if errors or missing:
            return self._invalid_result(
                resolved_id, validated, missing, errors, warnings, n_present=n_present
            )

        status = "valid_with_warnings" if warnings else "valid"
        return {
            "agent": AGENT_NAME,
            "status": status,
            "applicant_id": resolved_id,
            "validated_profile_features": validated,
            "missing_fields": missing,
            "validation_errors": errors,
            "warnings": warnings,
            "n_required_fields_present": n_present,
        }

    @staticmethod
    def _check_core_ranges(
        validated: Dict[str, Any],
        missing: List[str],
        errors: List[str],
        warnings: List[str],
    ) -> None:
        """Apply conservative, schema-aware checks to core fields."""
        if "AMT_INCOME_TOTAL" in validated:
            income = validated["AMT_INCOME_TOTAL"]
            if income <= 0:
                errors.append("AMT_INCOME_TOTAL must be greater than zero.")
        if "AMT_CREDIT" in validated:
            credit = validated["AMT_CREDIT"]
            if credit <= 0:
                errors.append("AMT_CREDIT must be greater than zero.")
        if "AMT_ANNUITY" in validated:
            annuity = validated["AMT_ANNUITY"]
            if annuity < 0:
                errors.append("AMT_ANNUITY cannot be negative.")
        if "DAYS_BIRTH" in validated:
            days_birth = validated["DAYS_BIRTH"]
            if days_birth >= 0:
                errors.append("DAYS_BIRTH must be negative in Home Credit format.")
            else:
                age_years = -days_birth / 365.25
                if not 18 <= age_years <= 100:
                    errors.append("Implied applicant age must be between 18 and 100 years.")
        if "DAYS_EMPLOYED" in validated:
            days_employed = validated["DAYS_EMPLOYED"]
            if days_employed == DAYS_EMPLOYED_SENTINEL:
                return
            if days_employed > 0:
                errors.append("DAYS_EMPLOYED must be non-positive in Home Credit format.")
        if missing:
            warnings.append("Required application fields are missing: " + ", ".join(missing))

    @staticmethod
    def _invalid_result(
        applicant_id: Optional[int],
        validated: Dict[str, Any],
        missing: List[str],
        errors: List[str],
        warnings: List[str],
        n_present: int = 0,
    ) -> Dict[str, Any]:
        return {
            "agent": AGENT_NAME,
            "status": "invalid",
            "applicant_id": applicant_id,
            "validated_profile_features": validated,
            "missing_fields": missing,
            "validation_errors": errors,
            "warnings": warnings,
            "n_required_fields_present": n_present,
        }
