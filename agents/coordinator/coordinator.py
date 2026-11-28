"""Deterministic coordinator for the four-stage credit-risk workflow.

LangGraph is intentionally not used: the workflow is a fixed, auditable sequence
with one conditional branch for Transaction Agent history availability. A plain
Python coordinator is easier to test offline and provides no loss of correctness
for this linear pipeline. LLM explanation is a separate final step, never part
of prediction or policy.
"""

from __future__ import annotations

from typing import Any, Dict, Mapping, Optional

from agents.application_agent import ApplicationAgent
from agents.coordinator.policy import BusinessPolicy
from agents.decision_agent.agent import DecisionAgent
from agents.profile_agent import ProfileAgent
from agents.transaction_agent import TransactionAgent
from src.common.explanation import ExplanationService


class Coordinator:
    """Run Application, Profile, Transaction and Decision agents in sequence."""

    def __init__(
        self,
        application_agent: Optional[ApplicationAgent] = None,
        profile_agent: Optional[ProfileAgent] = None,
        transaction_agent: Optional[TransactionAgent] = None,
        decision_agent: Optional[DecisionAgent] = None,
        policy: Optional[BusinessPolicy] = None,
        explanation_service: Optional[ExplanationService] = None,
    ) -> None:
        self.application_agent = application_agent or ApplicationAgent()
        self.profile_agent = profile_agent or ProfileAgent()
        self.transaction_agent = transaction_agent or TransactionAgent()
        self.decision_agent = decision_agent or DecisionAgent()
        self.policy = policy or BusinessPolicy()
        self.explanation_service = explanation_service or ExplanationService()

    @classmethod
    def create_default(
        cls,
        explanation_service: Optional[ExplanationService] = None,
    ) -> "Coordinator":
        """Create a coordinator wired to the locally trained agents."""
        return cls(explanation_service=explanation_service)

    def evaluate(self, request: Mapping[str, Any]) -> Dict[str, Any]:
        """Evaluate one applicant and return a fully structured response."""
        if not isinstance(request, Mapping):
            raise ValueError("Evaluation request must be a mapping.")

        applicant_data = request.get("applicant_data")
        if applicant_data is None:
            applicant_data = request.get("application")
        if applicant_data is None:
            raise ValueError("Request must contain 'applicant_data' or 'application'.")

        applicant_id = request.get("applicant_id")
        user_prompt = request.get("user_prompt")
        explanation_enabled = bool(request.get("explanation_enabled", True))

        warnings: list[str] = []

        application_validation = self.application_agent.validate(
            applicant_data,
            applicant_id=applicant_id,
        )
        if application_validation["applicant_id"] is not None:
            applicant_id = application_validation["applicant_id"]
        warnings.extend(application_validation.get("warnings") or [])

        if application_validation["status"] == "invalid":
            profile = self._skipped("profile_agent", applicant_id, "Application validation failed.")
            transaction = self._skipped(
                "transaction_agent", applicant_id, "Application validation failed."
            )
            final = self._not_run(applicant_id, "Application validation failed.")
        else:
            profile = self._run_profile(applicant_data, applicant_id, application_validation, warnings)
            transaction = self._run_transaction(request, applicant_id, warnings)
            final = self._run_decision(profile, transaction, applicant_id, warnings)

        statuses = {
            "application_validation": application_validation["status"],
            "profile_agent": profile["status"],
            "transaction_agent": transaction["status"],
            "decision_agent": final["status"],
        }
        agent_statuses = {
            name: status
            for name, status in statuses.items()
            if name != "application_validation"
        }
        policy_result = self.policy.decide(
            final,
            application_validation=application_validation,
            upstream_statuses=agent_statuses,
        )

        snapshot = {
            "applicant_id": applicant_id,
            "application_validation": application_validation,
            "profile_assessment": profile,
            "transaction_assessment": transaction,
            "final_decision": final,
            "business_recommendation": policy_result,
        }
        explanation = self.explanation_service.explain(
            snapshot,
            user_prompt=user_prompt,
            enabled=explanation_enabled,
        )

        healthy_statuses = {"valid", "valid_with_warnings", "predicted", "no_history"}
        for agent_name, status in statuses.items():
            if status not in healthy_statuses:
                warnings.append(f"{agent_name} returned status '{status}'.")

        # Completion means every stage reached a usable state, not merely that
        # the Decision Agent produced a probability. A degraded Transaction Agent
        # can coexist with a predicted final result and must not be hidden.
        evaluation_status = (
            "completed"
            if final["status"] == "predicted"
            and all(status in healthy_statuses for status in statuses.values())
            else "degraded"
        )

        return {
            "applicant_id": applicant_id,
            "evaluation_status": evaluation_status,
            "application_validation": application_validation,
            "transaction_assessment": transaction,
            "profile_assessment": profile,
            "final_decision": final,
            "business_recommendation": policy_result,
            "explanation": explanation,
            "statuses": statuses,
            "warnings": warnings,
        }

    # ------------------------------------------------------------------
    # Stage runners
    # ------------------------------------------------------------------

    def _run_profile(
        self,
        applicant_data: Mapping[str, Any],
        applicant_id: Optional[int],
        application_validation: Mapping[str, Any],
        warnings: list[str],
    ) -> Dict[str, Any]:
        features = application_validation.get("validated_profile_features") or {}
        try:
            return self.profile_agent.predict(
                features,
                applicant_id=applicant_id,
                raise_on_missing_model=False,
            )
        except Exception as exc:
            message = f"Profile Agent failed: {type(exc).__name__}: {exc}"
            warnings.append(message)
            return self._degraded("profile_agent", applicant_id, "agent_error", message)

    def _run_transaction(
        self,
        request: Mapping[str, Any],
        applicant_id: Optional[int],
        warnings: list[str],
    ) -> Dict[str, Any]:
        history = request.get("transaction_history")
        try:
            return self.transaction_agent.predict(
                history,
                applicant_id=applicant_id,
                raise_on_missing_model=False,
            )
        except Exception as exc:
            message = f"Transaction Agent failed: {type(exc).__name__}: {exc}"
            warnings.append(message)
            return self._degraded("transaction_agent", applicant_id, "agent_error", message)

    def _run_decision(
        self,
        profile: Mapping[str, Any],
        transaction: Mapping[str, Any],
        applicant_id: Optional[int],
        warnings: list[str],
    ) -> Dict[str, Any]:
        profile_probability = profile.get("default_probability")
        has_history = bool(transaction.get("has_history"))
        transaction_probability = transaction.get("default_probability")

        if profile.get("status") != "predicted" or profile_probability is None:
            return self._not_run(applicant_id, "Profile Agent did not produce a probability.")
        if has_history and transaction_probability is None:
            return self._not_run(
                applicant_id,
                "Transaction history exists but no usable transaction probability was produced.",
            )

        try:
            return self.decision_agent.predict(
                profile_default_probability=profile_probability,
                transaction_default_probability=transaction_probability,
                has_transaction_history=has_history,
                applicant_id=applicant_id,
                raise_on_missing_model=False,
            )
        except Exception as exc:
            message = f"Decision Agent failed: {type(exc).__name__}: {exc}"
            warnings.append(message)
            return self._degraded("decision_agent", applicant_id, "agent_error", message)

    # ------------------------------------------------------------------
    # Structured fallbacks
    # ------------------------------------------------------------------

    @staticmethod
    def _skipped(agent_name: str, applicant_id: Optional[int], reason: str) -> Dict[str, Any]:
        return {
            "agent": agent_name,
            "status": "skipped",
            "applicant_id": applicant_id,
            "default_probability": None,
            "error": reason,
        }

    def _not_run(self, applicant_id: Optional[int], reason: str) -> Dict[str, Any]:
        return {
            "agent": "decision_agent",
            "status": "not_run",
            "applicant_id": applicant_id,
            "default_probability": None,
            "threshold": getattr(self.decision_agent, "threshold", None),
            "predicted_class": None,
            "risk_label": "Not run",
            "has_transaction_history": None,
            "error": reason,
            "metadata": {"reason": reason},
        }

    @staticmethod
    def _degraded(
        agent_name: str,
        applicant_id: Optional[int],
        status: str,
        message: str,
    ) -> Dict[str, Any]:
        return {
            "agent": agent_name,
            "status": status,
            "applicant_id": applicant_id,
            "default_probability": None,
            "threshold": None,
            "predicted_class": None,
            "risk_label": "Unavailable",
            "error": message,
        }
