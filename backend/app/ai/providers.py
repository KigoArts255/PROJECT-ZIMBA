"""Provider-neutral LLM layer. Swap providers without touching application logic."""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional, Sequence

import httpx

from app.ai.base import AIProvider, AIProviderError, Messages
from app.ai.rules import RuleProvider
from app.config import Settings

logger = logging.getLogger("zimba.ai")

def _plain_messages(messages: Messages) -> Messages:
    # Tool results are fed back as user-role text, labelled as untrusted data by the orchestrator.
    return [{"role": "user" if m["role"] == "tool" else m["role"], "content": m["content"]} for m in messages]


class _HttpProvider(AIProvider):
    def __init__(self, base_url: str, model: str, api_key: str = "", timeout: float = 30.0, transport: Optional[httpx.BaseTransport] = None):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self._client = httpx.Client(timeout=timeout, transport=transport)

    def _post(self, url: str, headers: Dict[str, str], payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            response = self._client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise AIProviderError(f"{self.name} request failed: {exc.__class__.__name__}") from exc
        if response.status_code >= 400:
            raise AIProviderError(f"{self.name} returned HTTP {response.status_code}")
        try:
            body = response.json()
        except ValueError as exc:
            raise AIProviderError(f"{self.name} returned invalid JSON") from exc
        if not isinstance(body, dict):
            raise AIProviderError(f"{self.name} returned an unexpected payload")
        return body


class OpenAICompatibleProvider(_HttpProvider):
    name = "openai"

    def generate_response(self, messages, tools=None):
        body = self._post(
            f"{self.base_url}/chat/completions",
            {"Authorization": f"Bearer {self.api_key}"},
            {"model": self.model, "messages": _plain_messages(messages)},
        )
        try:
            text = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise AIProviderError("openai response had no message content") from exc
        if not isinstance(text, str) or not text.strip():
            raise AIProviderError("openai returned an empty reply")
        return text


class OllamaProvider(_HttpProvider):
    name = "ollama"

    def generate_response(self, messages, tools=None):
        body = self._post(
            f"{self.base_url}/api/chat",
            {},
            {"model": self.model, "messages": _plain_messages(messages), "stream": False},
        )
        try:
            text = body["message"]["content"]
        except (KeyError, TypeError) as exc:
            raise AIProviderError("ollama response had no message content") from exc
        if not isinstance(text, str) or not text.strip():
            raise AIProviderError("ollama returned an empty reply")
        return text


class AnthropicProvider(_HttpProvider):
    name = "anthropic"

    @staticmethod
    def _split(messages: Messages):
        system_parts, turns = [], []
        for m in _plain_messages(messages):
            if m["role"] == "system":
                system_parts.append(m["content"])
            elif turns and turns[-1]["role"] == m["role"]:
                turns[-1]["content"] += "\n\n" + m["content"]  # the API requires alternating roles
            else:
                turns.append({"role": m["role"], "content": m["content"]})
        if not turns or turns[0]["role"] != "user":
            turns.insert(0, {"role": "user", "content": "(conversation start)"})
        return "\n\n".join(system_parts), turns

    def generate_response(self, messages, tools=None):
        system, turns = self._split(messages)
        payload: Dict[str, Any] = {"model": self.model, "max_tokens": 1024, "messages": turns}
        if system:
            payload["system"] = system
        body = self._post(
            f"{self.base_url}/v1/messages",
            {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
            payload,
        )
        blocks = body.get("content")
        if not isinstance(blocks, list):
            raise AIProviderError("anthropic response had no content")
        text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
        if not text.strip():
            raise AIProviderError("anthropic returned an empty reply")
        return text


class FallbackProvider(AIProvider):
    """Retry each provider, then fall through to the next one."""

    def __init__(self, providers: Sequence[AIProvider], retries: int = 1):
        if not providers:
            raise ValueError("FallbackProvider needs at least one provider")
        self.providers = list(providers)
        self.retries = retries
        self.name = self.providers[0].name

    def generate_response(self, messages, tools=None):
        for provider in self.providers:
            for attempt in range(self.retries + 1):
                try:
                    return provider.generate_response(messages, tools)
                except AIProviderError as exc:
                    logger.warning("Provider %s failed (attempt %d): %s", provider.name, attempt + 1, exc)
        raise AIProviderError("All AI providers failed")


FALLBACK_REPLY = (
    "The AI service is unavailable right now, so I can only handle built-in commands "
    "such as opening applications, checking the system, or searching your files."
)


def build_provider(settings: Settings, transport: Optional[httpx.BaseTransport] = None) -> AIProvider:
    if settings.ai_provider == "offline":
        return RuleProvider()
    cls = {"openai": OpenAICompatibleProvider, "anthropic": AnthropicProvider, "ollama": OllamaProvider}[settings.ai_provider]
    primary = cls(settings.ai_base_url, settings.ai_model, settings.ai_api_key, transport=transport)
    return FallbackProvider([primary, RuleProvider(general_reply=FALLBACK_REPLY)])
