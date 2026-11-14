"""Provider-agnostic text-to-validated-JSON boundary.

The application supplies a Pydantic schema and instructions; *only this module*
knows how to call model providers. No provider credentials or clients are created
at import time, so health checks and offline tests work without API keys.

Default transport: OpenAI-compatible HTTP (httpx, already a dependency).
Optional transport: LiteLLM, for native Anthropic/Bedrock/Vertex and others.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Protocol, TypeVar

import httpx
from dotenv import load_dotenv

load_dotenv()
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class AIConfigurationError(RuntimeError):
    """A selected provider/model lacks required configuration."""


class AIProviderError(RuntimeError):
    """Provider call failed; safe to surface only a generic message to clients."""


class AIInvalidResponse(ValueError):
    """Provider returned text that does not satisfy the Pydantic contract."""


class StructuredProvider(Protocol):
    def generate(self, schema: type[T], system_prompt: str, user_prompt: str) -> T: ...


# These are OpenAI Chat Completions-compatible endpoints, NOT all native APIs.
# AI_BASE_URL overrides this list for custom providers/proxies/local servers.
ENDPOINTS = {
    "openai": "https://api.openai.com/v1",
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "together": "https://api.together.xyz/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "mistral": "https://api.mistral.ai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "ollama": "http://localhost:11434/v1",
    "custom": "",
}
KEY_ENV = {
    "openai": "OPENAI_API_KEY", "groq": "GROQ_API_KEY", "openrouter": "OPENROUTER_API_KEY",
    "together": "TOGETHER_API_KEY", "deepseek": "DEEPSEEK_API_KEY",
    "mistral": "MISTRAL_API_KEY", "gemini": "GEMINI_API_KEY",
}


def _model_prompt(schema: type[BaseModel], system_prompt: str) -> str:
    json_schema = json.dumps(schema.model_json_schema(), ensure_ascii=False)
    return (system_prompt.strip() + "\n\n" +
            "Return ONLY one JSON object satisfying this JSON Schema; no Markdown, no explanation.\n" +
            "If you are uncertain, do not invent sources, quotations, or citations.\n" +
            f"JSON Schema: {json_schema}")


def _validate_json(raw: str, schema: type[T]) -> T:
    text = raw.strip()
    # Tolerate an optional fenced response from models without JSON mode.
    match = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S | re.I)
    if match:
        text = match.group(1)
    try:
        return schema.model_validate_json(text)
    except (ValidationError, ValueError) as exc:
        raise AIInvalidResponse(f"Provider response did not match {schema.__name__}") from exc


@dataclass(frozen=True)
class CompatibleProvider:
    model: str
    base_url: str
    api_key: str
    timeout: float = 90.0

    def generate(self, schema: type[T], system_prompt: str, user_prompt: str) -> T:
        messages = [
            {"role": "system", "content": _model_prompt(schema, system_prompt)},
            {"role": "user", "content": user_prompt},
        ]
        try:
            # Generic completions request is maximally compatible with different vendors;
            # Pydantic validation stays local rather than relying on vendor JSON modes.
            response = httpx.post(
                self.base_url.rstrip("/") + "/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={"model": self.model, "messages": messages},
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise AIProviderError("Provider returned an empty text response")
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise AIProviderError("The selected AI provider could not complete the request") from exc
        return _validate_json(content, schema)


@dataclass(frozen=True)
class LiteLLMProvider:
    """Optional transport: provider/model routing via `litellm` (install ai-extra)."""
    model: str
    timeout: float = 90.0
    api_key: str | None = None
    base_url: str | None = None

    def generate(self, schema: type[T], system_prompt: str, user_prompt: str) -> T:
        try:
            from litellm import completion
        except ImportError as exc:
            raise AIConfigurationError("Install provider extras: pip install -e '.[ai-extra]'") from exc
        kwargs = {"model": self.model, "messages": [
            {"role": "system", "content": _model_prompt(schema, system_prompt)},
            {"role": "user", "content": user_prompt},
        ], "timeout": self.timeout}
        if self.api_key:
            kwargs["api_key"] = self.api_key
        if self.base_url:
            kwargs["api_base"] = self.base_url
        try:
            result = completion(**kwargs)
            content = result.choices[0].message.content
        except Exception as exc:
            raise AIProviderError("The selected AI provider could not complete the request") from exc
        if not isinstance(content, str) or not content.strip():
            raise AIProviderError("Provider returned an empty text response")
        return _validate_json(content, schema)


def get_provider() -> StructuredProvider:
    """Select a transport and model via environment; never hardcode a vendor in AI tasks."""
    transport = os.getenv("AI_TRANSPORT", "compatible").strip().lower()
    provider = os.getenv("AI_PROVIDER", "openai").strip().lower()
    model = (os.getenv("AI_MODEL", "").strip() or
             (os.getenv("OPENAI_MODEL", "").strip() if provider == "openai" else ""))
    if not model:
        raise AIConfigurationError("AI_MODEL must be set when AI_MODE=live")
    try:
        timeout = float(os.getenv("AI_REQUEST_TIMEOUT", "90"))
    except ValueError as exc:
        raise AIConfigurationError("AI_REQUEST_TIMEOUT must be numeric") from exc
    if timeout <= 0 or timeout > 600:
        raise AIConfigurationError("AI_REQUEST_TIMEOUT must be between 0 and 600 seconds")
    key = os.getenv("AI_API_KEY", "").strip() or os.getenv(KEY_ENV.get(provider, ""), "").strip()
    base_url = os.getenv("AI_BASE_URL", "").strip()
    if transport == "litellm":
        # Provider-specific keys can also be supplied through LiteLLM's standard env vars.
        full_model = model if model.startswith(provider + "/") else f"{provider}/{model}"
        return LiteLLMProvider(model=full_model, api_key=key or None,
                               base_url=base_url or None, timeout=timeout)
    if transport != "compatible":
        raise AIConfigurationError("AI_TRANSPORT must be 'compatible' or 'litellm'")
    if provider not in ENDPOINTS and not base_url:
        raise AIConfigurationError("Unsupported compatible provider; use AI_BASE_URL or litellm")
    base_url = base_url or ENDPOINTS.get(provider, "")
    if not base_url.startswith(("https://", "http://")):
        raise AIConfigurationError("A valid AI_BASE_URL is required")
    if not key and provider != "ollama":
        raise AIConfigurationError(f"Set AI_API_KEY or {KEY_ENV.get(provider, 'the provider API key')}")
    return CompatibleProvider(model=model, base_url=base_url,
                              api_key=key or "ollama", timeout=timeout)
