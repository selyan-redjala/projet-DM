"""Agent-level LLM service wrapper for the Transaction Agent.

Delegates actual generation to a pluggable ``BaseLLMService`` (shared or
agent-specific) and defaults to ``UnconfiguredLLMService`` until the team
chooses an LLM provider.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from agents.transaction_agent.config import DEFAULT_PROMPT_PATH
from agents.transaction_agent.llm.prompt import build_transaction_prompt
from src.common.llm_base import BaseLLMService, LLMResponse, UnconfiguredLLMService


class TransactionLLMService:
    """Prepares grounded Transaction Agent prompts and invokes a configured LLM."""

    def __init__(
        self,
        llm_service: Optional[BaseLLMService] = None,
        prompt_path: Path | str = DEFAULT_PROMPT_PATH,
    ) -> None:
        self.llm_service: BaseLLMService = llm_service or UnconfiguredLLMService()
        self.prompt_path = Path(prompt_path)

    def explain_prediction(
        self,
        prediction_result: Dict[str, Any],
        user_prompt: Optional[str] = None,
    ) -> LLMResponse:
        """Build a grounded prompt from ML output and pass it to the LLM service."""
        request = build_transaction_prompt(
            prediction_result=prediction_result,
            user_prompt=user_prompt,
            prompt_path=self.prompt_path,
        )
        return self.llm_service.generate(request)
