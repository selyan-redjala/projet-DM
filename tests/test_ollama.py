"""Tests for the optional Ollama adapter using mocked HTTP responses."""

from __future__ import annotations

import json
import urllib.error
from typing import Any

import pytest

from src.common.llm_base import LLMRequest
from src.common.ollama import OllamaLLMService

REQUEST = LLMRequest(system_prompt="system", user_prompt="user")


class FakeResponse:
    def __init__(self, payload: bytes) -> None:
        self.payload = payload

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.payload


def _service() -> OllamaLLMService:
    return OllamaLLMService(base_url="http://ollama.test", model="llama3.2", enabled=True)


def test_not_configured_never_calls_network() -> None:
    service = OllamaLLMService(model="llama3.2", enabled=False)

    assert service.is_configured is False
    assert service.generate(REQUEST).status == "not_configured"


def test_success_response(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    def fake_urlopen(request: Any, timeout: float) -> FakeResponse:
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse(json.dumps({"response": '{"summary":"ok"}'}).encode("utf-8"))

    monkeypatch.setattr("src.common.ollama.urllib.request.urlopen", fake_urlopen)
    result = _service().generate(REQUEST)

    assert result.status == "success"
    assert result.text == '{"summary":"ok"}'
    assert result.provider == "ollama"
    assert result.model == "llama3.2"
    assert captured["url"] == "http://ollama.test/api/generate"
    assert captured["body"]["format"] == "json"


def test_http_error_is_normalized(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_urlopen(_request: Any, timeout: float) -> FakeResponse:
        raise urllib.error.HTTPError("http://ollama.test", 503, "unavailable", {}, None)

    monkeypatch.setattr("src.common.ollama.urllib.request.urlopen", fake_urlopen)
    result = _service().generate(REQUEST)

    assert result.status == "unavailable"
    assert result.text is None
    assert "503" in (result.message or "")


def test_malformed_json_response(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "src.common.ollama.urllib.request.urlopen",
        lambda _request, timeout: FakeResponse(b"not json"),
    )

    result = _service().generate(REQUEST)

    assert result.status == "malformed_response"
    assert result.text is None
