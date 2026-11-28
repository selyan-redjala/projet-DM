"""Configurable, educational business policy layered above the trained model.

This module does **not** produce a credit score. The Decision Agent's probability
and threshold are passed through unchanged; this policy only maps them to an
illustrative ``approve`` / ``manual_review`` / ``reject`` recommendation. It is not
a validated lending rule and must not be represented as one.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional


def _env_float(name: str, default: float) -> float:
    """Read a finite float from the environment, falling back safely."""
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return value if 0.0 <= value < 0.5 else default


@dataclass(frozen=True)
class BusinessPolicyConfig:
    """Margins around the frozen Decision Agent threshold.

    ``approve_margin``: recommend approval at or below ``threshold - margin``.
    ``reject_margin``: recommend rejection at or above ``threshold + margin``.
    Probabilities in between, or any incomplete evaluation, go to manual review.

    ``manual_review_on_unavailable`` defaults to true: a degraded upstream stage
    forces manual review even when the final probability is usable. Setting it
    false records the degraded status but still applies the frozen probability
    rule. It never overrides a missing final probability.
    """

    approve_margin: float = 0.02
    reject_margin: float = 0.05
    manual_review_on_unavailable: bool = True

    @classmethod
    def from_env(cls) -> "BusinessPolicyConfig":
        """Build a configuration from optional environment variables."""
        return cls(
            approve_margin=_env_float("POLICY_APPROVE_MARGIN", 0.02),
            reject_margin=_env_float("POLICY_REJECT_MARGIN", 0.05),
            manual_review_on_unavailable=os.getenv(
                "POLICY_MANUAL_REVIEW_ON_UNAVAILABLE", "true"
            ).strip().lower()
            not in {"0", "false", "no", "off"},
        )

    def validate(self) -> None:
        """Validate margins; both must be non-negative and below 0.5."""
        if not 0.0 <= self.approve_margin < 0.5:
            raise ValueError("approve_margin must be in [0, 0.5).")
        if not 0.0 <= self.reject_margin < 0.5:
            raise ValueError("reject_margin must be in [0, 0.5).")


class BusinessPolicy:
    """Turn frozen model output into a transparent, configurable recommendation."""

    def __init__(self, config: Optional[BusinessPolicyConfig] = None) -> None:
        self.config = config or BusinessPolicyConfig.from_env()
        self.config.validate()

    def decide(
        self,
        final_decision: Mapping[str, Any],
        application_validation: Optional[Mapping[str, Any]] = None,
        upstream_statuses: Optional[Mapping[str, str]] = None,
    ) -> Dict[str, Any]:
        """Return a recommendation dictionary without changing model probability."""
        threshold = self._finite_or_none(final_decision.get("threshold"))
        probability = self._finite_or_none(final_decision.get("default_probability"))
        final_status = str(final_decision.get("status") or "not_run")
        statuses = dict(upstream_statuses or {})

        blocking: list[str] = []
        notes: list[str] = []
        rule_reasons: list[str] = []
        recommendation = "manual_review"

        if application_validation is not None and application_validation.get("status") == "invalid":
            blocking.append("Application validation did not produce a usable record.")
        if final_status != "predicted":
            blocking.append(f"Final model status is '{final_status}'; no usable probability was produced.")
        if probability is None:
            blocking.append("Final default probability is unavailable.")
        for agent_name, status in statuses.items():
            if status in {"predicted", "no_history"}:
                continue
            message = f"{agent_name} status is '{status}'."
            if self.config.manual_review_on_unavailable:
                blocking.append(message)
            else:
                # Opting out only suppresses the forced review; it cannot change
                # the frozen probability or hide the degraded stage from the audit.
                notes.append(message)

        if probability is not None and threshold is not None and not blocking:
            approve_below = threshold - self.config.approve_margin
            reject_above = threshold + self.config.reject_margin
            if probability <= approve_below:
                recommendation = "approve"
                rule_reasons.append(
                    f"Probability {probability:.6f} is at or below the illustrative "
                    f"approval boundary {approve_below:.6f}."
                )
            elif probability >= reject_above:
                recommendation = "reject"
                rule_reasons.append(
                    f"Probability {probability:.6f} is at or above the illustrative "
                    f"rejection boundary {reject_above:.6f}."
                )
            else:
                rule_reasons.append(
                    f"Probability {probability:.6f} falls in the configurable manual-review "
                    f"band ({approve_below:.6f}, {reject_above:.6f})."
                )

        reasons = notes + rule_reasons if not blocking else blocking + notes
        if not reasons:
            reasons.append("Evaluation is incomplete, so no automated recommendation is issued.")

        return {
            "recommendation": recommendation,
            "reason": " ".join(reasons),
            "rule": "configurable_educational_policy_v1",
            "educational_only": True,
            "manual_review_on_unavailable": self.config.manual_review_on_unavailable,
            "model_probability_unchanged": True,
            "thresholds": {
                "decision_threshold": threshold,
                "approve_at_or_below": None if threshold is None else threshold - self.config.approve_margin,
                "reject_at_or_above": None if threshold is None else threshold + self.config.reject_margin,
                "approve_margin": self.config.approve_margin,
                "reject_margin": self.config.reject_margin,
            },
            "input_statuses": {
                "final_decision": final_status,
                **statuses,
            },
        }

    @staticmethod
    def _finite_or_none(value: Any) -> Optional[float]:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if number == number and abs(number) != float("inf") else None
