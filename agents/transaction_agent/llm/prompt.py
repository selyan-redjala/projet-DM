"""Prompt loader and formatter for Transaction Agent explanations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from agents.transaction_agent.config import DEFAULT_PROMPT_PATH
from src.common.llm_base import LLMRequest


def load_system_prompt(prompt_path: Path | str = DEFAULT_PROMPT_PATH) -> str:
    """Load the Transaction Agent system prompt template from disk."""
    path = Path(prompt_path)
    return path.read_text(encoding="utf-8").strip()


def build_transaction_prompt(
    prediction_result: Dict[str, Any],
    user_prompt: Optional[str] = None,
    prompt_path: Path | str = DEFAULT_PROMPT_PATH,
) -> LLMRequest:
    """Build a provider-agnostic LLMRequest grounded in Transaction Agent ML output."""
    system_prompt = load_system_prompt(prompt_path)

    structured_payload = {
        "agent": prediction_result.get("agent", "transaction_agent"),
        "status": prediction_result.get("status"),
        "applicant_id": prediction_result.get("applicant_id"),
        "has_history": prediction_result.get("has_history"),
        "sequence_length": prediction_result.get("sequence_length"),
        "default_probability": prediction_result.get("default_probability"),
        "threshold": prediction_result.get("threshold"),
        "predicted_class": prediction_result.get("predicted_class"),
        "risk_label": prediction_result.get("risk_label"),
        "history_summary": prediction_result.get("history_summary", {}),
    }

    sections = [
        "Transaction Agent ML Output (read-only ground truth):",
        json.dumps(structured_payload, indent=2),
    ]
    if user_prompt and user_prompt.strip():
        sections.append(f"User Question / Website Prompt:\n{user_prompt.strip()}")
    else:
        sections.append(
            "Task:\nExplain what the Transaction Agent observed and why this score "
            "should be interpreted alongside the Profile and Decision agents."
        )

    return LLMRequest(
        system_prompt=system_prompt,
        user_prompt="\n\n".join(sections),
        context=structured_payload,
        agent_name="transaction_agent",
    )
