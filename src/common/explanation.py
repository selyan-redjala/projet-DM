"""Grounded, read-only explanation layer for coordinator outputs.

Every explanation is built from a frozen snapshot of model outputs. The language
model receives that snapshot as context and can never return probabilities,
thresholds or recommendations that replace it. If the provider is absent,
unreachable, timed out or malformed, a deterministic text summary is returned.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Mapping, Optional

from src.common.llm_base import BaseLLMService, LLMRequest, LLMResponse, UnconfiguredLLMService

SYSTEM_PROMPT = """You explain an already-completed credit-risk evaluation.
Rules:
- Treat the supplied frozen outputs as the only source of quantitative facts.
- Never invent, estimate, round inconsistently, or change a probability, threshold, class or recommendation.
- Never state or infer the training TARGET label.
- Do not make an independent lending decision.
- Return JSON only with keys: summary (string), observations (array of up to 4 short strings), caveats (array of up to 3 short strings).
- Keep the explanation concise and plain language.
"""

_MAX_OBSERVATIONS = 4
_MAX_CAVEATS = 3
_MAX_TEXT_LENGTH = 1200


def _format_probability(value: Any) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "unavailable"
    return f"{number * 100:.2f}%"


def _format_threshold(value: Any) -> str:
    try:
        return f"{float(value):.6f}"
    except (TypeError, ValueError):
        return "unavailable"


def build_frozen_context(snapshot: Mapping[str, Any]) -> Dict[str, Any]:
    """Select only output fields that are safe to expose to the explanation layer."""
    final = snapshot.get("final_decision") or {}
    profile = snapshot.get("profile_assessment") or {}
    transaction = snapshot.get("transaction_assessment") or {}
    policy = snapshot.get("business_recommendation") or {}
    return {
        "applicant_id": snapshot.get("applicant_id"),
        "application_status": (snapshot.get("application_validation") or {}).get("status"),
        "profile": {
            "status": profile.get("status"),
            "default_probability": profile.get("default_probability"),
            "threshold": profile.get("threshold"),
            "risk_label": profile.get("risk_label"),
        },
        "transaction": {
            "status": transaction.get("status"),
            "default_probability": transaction.get("default_probability"),
            "threshold": transaction.get("threshold"),
            "risk_label": transaction.get("risk_label"),
            "has_history": transaction.get("has_history"),
        },
        "final_model": {
            "status": final.get("status"),
            "default_probability": final.get("default_probability"),
            "threshold": final.get("threshold"),
            "predicted_class": final.get("predicted_class"),
            "risk_label": final.get("risk_label"),
        },
        "policy": {
            "recommendation": policy.get("recommendation"),
            "reason": policy.get("reason"),
            "educational_only": policy.get("educational_only"),
        },
    }


def build_llm_request(
    snapshot: Mapping[str, Any],
    user_prompt: Optional[str] = None,
) -> LLMRequest:
    """Create an LLM request whose context is the frozen evaluation output."""
    context = build_frozen_context(snapshot)
    question = (user_prompt or "").strip() or "Explain this evaluation in plain language."
    user_text = (
        f"User question: {question}\n\n"
        "Frozen evaluation outputs (JSON, read-only):\n"
        + json.dumps(context, indent=2, ensure_ascii=False, default=str)
    )
    return LLMRequest(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_text,
        context=context,
        agent_name="explanation_service",
    )


def deterministic_explanation(
    snapshot: Mapping[str, Any],
    status: str,
    message: Optional[str] = None,
) -> Dict[str, Any]:
    """Build a grounded fallback explanation without calling any language model."""
    final = snapshot.get("final_decision") or {}
    profile = snapshot.get("profile_assessment") or {}
    transaction = snapshot.get("transaction_assessment") or {}
    policy = snapshot.get("business_recommendation") or {}

    probability = final.get("default_probability")
    if probability is None:
        summary = (
            "The final model did not produce a usable default probability, so the "
            "evaluation was routed to manual review."
        )
    else:
        summary = (
            f"The final model produced a default probability of "
            f"{_format_probability(probability)} at threshold "
            f"{_format_threshold(final.get('threshold'))}."
        )

    recommendation = policy.get("recommendation") or "manual_review"
    summary += (
        f" The configured educational policy recommendation is '{recommendation}'; "
        "this is not a validated lending decision."
    )

    observations: List[str] = []
    profile_probability = profile.get("default_probability")
    if profile_probability is not None:
        observations.append(
            f"Profile Agent: {_format_probability(profile_probability)} "
            f"(status: {profile.get('status')})."
        )
    else:
        observations.append(f"Profile Agent: status {profile.get('status')}.")

    if transaction.get("status") == "no_history":
        observations.append("Transaction Agent: no credit-card history was supplied.")
    elif transaction.get("default_probability") is not None:
        observations.append(
            f"Transaction Agent: {_format_probability(transaction.get('default_probability'))} "
            f"(status: {transaction.get('status')})."
        )
    else:
        observations.append(f"Transaction Agent: status {transaction.get('status')}.")

    if final.get("risk_label"):
        observations.append(f"Final model label: {final.get('risk_label')}.")

    return {
        "status": status,
        "source": "deterministic_fallback",
        "summary": summary,
        "observations": observations[:_MAX_OBSERVATIONS],
        "caveats": [
            "This explains already-computed outputs; it does not create or change a score.",
            "The policy rule is educational and configurable, not a validated lending standard.",
            "No training TARGET value is used or disclosed.",
        ][:_MAX_CAVEATS],
        "recommendation": recommendation,
        "provider": None,
        "model": None,
        "message": message,
        "prepared_prompt": None,
    }


def _extract_json(text: str) -> Dict[str, Any]:
    """Parse a JSON object from raw text, tolerating Markdown code fences."""
    candidate = text.strip()
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("LLM response did not contain a JSON object.")
    payload = json.loads(candidate[start : end + 1])
    if not isinstance(payload, dict):
        raise ValueError("LLM response JSON must be an object.")
    return payload


def _clean_string_list(value: Any, limit: int) -> List[str]:
    if not isinstance(value, list):
        raise ValueError("Expected a list of strings.")
    cleaned = [str(item).strip() for item in value if str(item).strip()]
    if not cleaned:
        raise ValueError("List must contain at least one non-empty string.")
    return [item[:_MAX_TEXT_LENGTH] for item in cleaned[:limit]]


class ExplanationService:
    """Validate LLM explanations and preserve the frozen recommendation."""

    def __init__(self, llm_service: Optional[BaseLLMService] = None) -> None:
        self.llm_service = llm_service or UnconfiguredLLMService()

    def explain(
        self,
        snapshot: Mapping[str, Any],
        user_prompt: Optional[str] = None,
        enabled: bool = True,
    ) -> Dict[str, Any]:
        """Return a grounded explanation dictionary for a frozen snapshot."""
        frozen_recommendation = (snapshot.get("business_recommendation") or {}).get(
            "recommendation", "manual_review"
        )

        if not enabled:
            return deterministic_explanation(
                snapshot, "disabled", "Explanation was disabled by the request."
            )
        if not self.llm_service.is_configured:
            return deterministic_explanation(
                snapshot,
                "not_configured",
                "No explanation provider is configured; using deterministic summary.",
            )

        request = build_llm_request(snapshot, user_prompt)
        try:
            response: LLMResponse = self.llm_service.generate(request)
        except Exception as exc:  # provider adapters may raise transport errors
            return deterministic_explanation(
                snapshot, "unavailable", f"Explanation provider raised: {type(exc).__name__}."
            )

        if response.status != "success" or not response.text or not response.text.strip():
            return deterministic_explanation(
                snapshot,
                response.status or "unavailable",
                response.message or "Explanation provider returned no usable text.",
            )

        try:
            payload = _extract_json(response.text)
            summary = str(payload["summary"]).strip()
            if not summary:
                raise ValueError("summary must not be empty.")
            observations = _clean_string_list(payload.get("observations", []), _MAX_OBSERVATIONS)
            caveats = _clean_string_list(payload.get("caveats", []), _MAX_CAVEATS)
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            return deterministic_explanation(
                snapshot, "malformed_response", f"LLM response failed validation: {exc}"
            )

        return {
            "status": "generated",
            "source": "language_model",
            "summary": summary[:_MAX_TEXT_LENGTH],
            "observations": observations,
            "caveats": caveats,
            # The recommendation is always copied from the frozen policy output.
            "recommendation": frozen_recommendation,
            "provider": response.provider,
            "model": response.model,
            "message": response.message,
            "prepared_prompt": None,
        }
