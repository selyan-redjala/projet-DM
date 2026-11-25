"""Provider-agnostic LLM interface and safe unconfigured placeholder.

This module prepares a clean contract so the project can later plug in either:
- one shared LLM service used across the Coordinator / agents, or
- agent-specific LLM adapters,

without committing to a specific provider, model, or paid API today.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class LLMRequest:
    """Structured prompt payload sent to an LLM service."""

    system_prompt: str
    user_prompt: str
    context: Dict[str, Any] = field(default_factory=dict)
    agent_name: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class LLMResponse:
    """Standardized response returned by any LLM service implementation."""

    status: str
    text: Optional[str]
    provider: Optional[str] = None
    model: Optional[str] = None
    message: Optional[str] = None
    prepared_prompt: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the response to a JSON-friendly dictionary."""
        return {
            "status": self.status,
            "text": self.text,
            "provider": self.provider,
            "model": self.model,
            "message": self.message,
            "prepared_prompt": self.prepared_prompt,
        }


class BaseLLMService(ABC):
    """Abstract base class for future shared or agent-specific LLM backends."""

    @property
    @abstractmethod
    def is_configured(self) -> bool:
        """Return True when a real LLM backend is configured and ready."""

    @abstractmethod
    def generate(self, request: LLMRequest) -> LLMResponse:
        """Execute or prepare an LLM completion for the given request."""


class UnconfiguredLLMService(BaseLLMService):
    """Safe placeholder used before an LLM provider is selected.

    It never invents model completions or calls external APIs. Instead, it
    returns the prepared prompt and explicitly reports ``not_configured``.
    """

    @property
    def is_configured(self) -> bool:
        return False

    def generate(self, request: LLMRequest) -> LLMResponse:
        combined_prompt = (
            f"[SYSTEM]\n{request.system_prompt.strip()}\n\n"
            f"[USER / CONTEXT]\n{request.user_prompt.strip()}"
        )
        return LLMResponse(
            status="not_configured",
            text=None,
            provider=None,
            model=None,
            message=(
                "No LLM provider is configured yet. Prompt was prepared for "
                "inspection without calling an external or local LLM."
            ),
            prepared_prompt=combined_prompt,
        )
