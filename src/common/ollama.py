"""Optional Ollama adapter implementing the provider-agnostic LLM contract.

Ollama is never required for prediction. The adapter is configured explicitly via
``LLM_PROVIDER=ollama`` plus ``OLLAMA_MODEL`` and is safe to leave disabled.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

from src.common.llm_base import BaseLLMService, LLMRequest, LLMResponse

DEFAULT_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_TIMEOUT_SECONDS = 20.0


def _combined_prompt(request: LLMRequest) -> str:
    return (
        f"[SYSTEM]\n{request.system_prompt.strip()}\n\n"
        f"[USER / CONTEXT]\n{request.user_prompt.strip()}"
    )


class OllamaLLMService(BaseLLMService):
    """Generate explanations through a local or remote Ollama HTTP endpoint."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        enabled: Optional[bool] = None,
    ) -> None:
        provider = os.getenv("LLM_PROVIDER", "").strip().lower()
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", DEFAULT_BASE_URL)).rstrip("/")
        self.model = (model or os.getenv("OLLAMA_MODEL", "")).strip()
        self.timeout_seconds = float(
            timeout_seconds or os.getenv("OLLAMA_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS)
        )
        self._enabled = (
            enabled
            if enabled is not None
            else provider == "ollama" and bool(self.model)
        )

    @classmethod
    def from_env(cls) -> "OllamaLLMService":
        """Create an adapter from environment variables only."""
        return cls()

    @property
    def is_configured(self) -> bool:
        """Return True only when Ollama was explicitly selected and has a model."""
        return bool(self._enabled and self.base_url and self.model)

    def generate(self, request: LLMRequest) -> LLMResponse:
        """Call Ollama's generate endpoint and normalize transport failures."""
        if not self.is_configured:
            return LLMResponse(
                status="not_configured",
                text=None,
                message="LLM_PROVIDER is not 'ollama' or OLLAMA_MODEL is empty.",
            )

        prompt = _combined_prompt(request)
        payload: Dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0, "num_predict": 500},
        }
        endpoint = f"{self.base_url}/api/generate"
        data = json.dumps(payload).encode("utf-8")
        http_request = urllib.request.Request(
            endpoint,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                http_request, timeout=self.timeout_seconds
            ) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            return LLMResponse(
                status="unavailable",
                text=None,
                provider="ollama",
                model=self.model,
                message=f"Ollama returned HTTP {exc.code}.",
            )
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return LLMResponse(
                status="timeout" if isinstance(exc, TimeoutError) else "unavailable",
                text=None,
                provider="ollama",
                model=self.model,
                message=f"Ollama request failed: {type(exc).__name__}.",
            )

        try:
            body = json.loads(raw.decode("utf-8"))
            text = body.get("response")
            if not isinstance(text, str) or not text.strip():
                raise ValueError("Ollama response contained no text.")
        except (UnicodeDecodeError, ValueError, json.JSONDecodeError, AttributeError) as exc:
            return LLMResponse(
                status="malformed_response",
                text=None,
                provider="ollama",
                model=self.model,
                message=f"Ollama response failed validation: {exc}",
            )

        return LLMResponse(
            status="success",
            text=text,
            provider="ollama",
            model=self.model,
            prepared_prompt=prompt,
        )
