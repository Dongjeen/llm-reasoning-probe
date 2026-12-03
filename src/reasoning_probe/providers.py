"""LLM providers behind one tiny interface: `ask(prompt) -> str`.

Models are written as "provider:model", for example
    openai:<model>        OpenAI (or any OpenAI-compatible server via OPENAI_BASE_URL)
    azure:<deployment>    Azure OpenAI
    anthropic:<model>     Anthropic
    mock:perfect          offline fake that always answers correctly
    mock:naive            offline fake that makes the classic mistakes

SDKs are imported lazily so that you only install what you use.
"""

from __future__ import annotations

import os
from typing import Protocol

from .problems import Problem


class Provider(Protocol):
    name: str

    def ask(self, prompt: str) -> str: ...


class ProviderError(RuntimeError):
    pass


class TokenLimitError(ProviderError):
    """The model used its whole token budget (often on hidden reasoning) before writing an answer."""


def _require_env(var: str) -> str:
    value = os.environ.get(var)
    if not value:
        raise ProviderError(f"Environment variable {var} is not set (see .env.example)")
    return value


def chat_kwargs(model: str, prompt: str, temperature: float | None, max_tokens: int) -> dict:
    """Arguments for an OpenAI-style chat completion.

    Reasoning models (gpt-5, o-series) reject `max_tokens` and any non-default temperature,
    so we use `max_completion_tokens` and only send temperature when the user asked for one.
    """
    kwargs: dict = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_completion_tokens": max_tokens,
    }
    if temperature is not None:
        kwargs["temperature"] = temperature
    return kwargs


def response_text(resp, max_tokens: int) -> str:
    """Return the reply text, or raise if the token budget ran out before any answer was written."""
    choice = resp.choices[0]
    text = choice.message.content or ""
    if choice.finish_reason == "length" and not text.strip():
        raise TokenLimitError(f"hit the {max_tokens}-token limit before writing an answer; raise --max-tokens")
    return text


class OpenAIProvider:
    def __init__(self, model: str, temperature: float | None, max_tokens: int):
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise ProviderError("Install the OpenAI SDK: pip install '.[openai]'") from exc
        self.name = f"openai:{model}"
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._client = OpenAI(api_key=_require_env("OPENAI_API_KEY"), base_url=os.environ.get("OPENAI_BASE_URL"))

    def ask(self, prompt: str) -> str:
        resp = self._client.chat.completions.create(
            **chat_kwargs(self._model, prompt, self._temperature, self._max_tokens)
        )
        return response_text(resp, self._max_tokens)


class AzureOpenAIProvider(OpenAIProvider):
    def __init__(self, deployment: str, temperature: float | None, max_tokens: int):
        try:
            from openai import AzureOpenAI
        except ImportError as exc:
            raise ProviderError("Install the OpenAI SDK: pip install '.[openai]'") from exc
        self.name = f"azure:{deployment}"
        self._model = deployment
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._client = AzureOpenAI(
            api_key=_require_env("AZURE_OPENAI_API_KEY"),
            azure_endpoint=_require_env("AZURE_OPENAI_ENDPOINT"),
            api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2025-04-01-preview"),
        )


class AnthropicProvider:
    def __init__(self, model: str, temperature: float | None, max_tokens: int):
        try:
            import anthropic
        except ImportError as exc:
            raise ProviderError("Install the Anthropic SDK: pip install '.[anthropic]'") from exc
        self.name = f"anthropic:{model}"
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._client = anthropic.Anthropic(api_key=_require_env("ANTHROPIC_API_KEY"))

    def ask(self, prompt: str) -> str:
        kwargs: dict = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if self._temperature is not None:
            kwargs["temperature"] = self._temperature
        resp = self._client.messages.create(**kwargs)
        return "".join(block.text for block in resp.content if block.type == "text")


# --- offline fakes -------------------------------------------------------------

_PERFECT = {
    "decimal-compare": "9.9",
    "strawberry-count": "3",
    "strawberry-vs-cherry": "strawberry",
    "horse-thief": "238.2",
    "car-wash": "drive",
    "water-jugs": "fill 7, pour 7 5, empty 5, pour 7 5, fill 7, pour 7 5, empty 5, pour 7 5, fill 7, pour 7 5",
}

# The well-known failure modes these puzzles were designed to expose.
_NAIVE = {
    "decimal-compare": "9.11",
    "strawberry-count": "2",
    "strawberry-vs-cherry": "cherry",
    "horse-thief": "23",
    "car-wash": "walk",
    "water-jugs": "fill 12, pour 12 7, pour 7 5",
}


class MockProvider:
    """Deterministic fake used for demos and tests. Needs no network or API key."""

    def __init__(self, variant: str, problems: list[Problem]):
        table = {"perfect": _PERFECT, "naive": _NAIVE}.get(variant)
        if table is None:
            raise ProviderError(f"Unknown mock variant '{variant}' (use perfect or naive)")
        self.name = f"mock:{variant}"
        # Map each full prompt (any language) back to its problem's canned answer.
        self._answers = {p.prompt(lang): table.get(p.id, "I don't know") for p in problems for lang in p.prompts}

    def ask(self, prompt: str) -> str:
        return f"Let me think step by step...\nANSWER: {self._answers.get(prompt, 'I dont know')}"


def make_provider(
    spec: str, problems: list[Problem], temperature: float | None = None, max_tokens: int = 16000
) -> Provider:
    kind, sep, model = spec.partition(":")
    if not sep or not model:
        raise ProviderError(f"Model must look like 'provider:model', got '{spec}'")
    kind = kind.lower()
    if kind == "mock":
        return MockProvider(model, problems)
    if kind == "openai":
        return OpenAIProvider(model, temperature, max_tokens)
    if kind == "azure":
        return AzureOpenAIProvider(model, temperature, max_tokens)
    if kind == "anthropic":
        return AnthropicProvider(model, temperature, max_tokens)
    raise ProviderError(f"Unknown provider '{kind}' (use openai, azure, anthropic or mock)")
