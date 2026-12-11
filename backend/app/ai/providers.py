
import os


# =========================
# AI Exceptions
# =========================

class AIConfigurationError(Exception):
    """Raised when the AI provider configuration is missing or invalid."""
    pass


class AIProviderError(Exception):
    """Raised when the AI provider request fails; no private response content."""
    def __init__(self, message, *, status=None, retry_after=None):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after

    @property
    def public_reason(self):
        return {401: 'AI provider authentication failed', 403: 'AI provider denied access',
                429: 'AI provider rate limit reached', 400: 'AI provider rejected the request',
                404: 'AI model or endpoint was not found'}.get(self.status, 'AI provider temporarily unavailable')


class AIInvalidResponse(Exception):
    """Raised when the AI provider returns an invalid response."""
    pass


# =========================
# Base Provider
# =========================

class BaseProvider:
    def __init__(self, api_key, model, base_url=None):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url


# =========================
# Providers
# =========================

class OpenAIProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("OPENAI_API_KEY"),
            model=os.getenv("OPENAI_MODEL")
        )


class GeminiProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("GEMINI_API_KEY"),
            model=os.getenv("GEMINI_MODEL"),
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
        )


class OpenRouterProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("OPENROUTER_API_KEY"),
            model=os.getenv("OPENROUTER_MODEL"),
            base_url="https://openrouter.ai/api/v1"
        )


class GroqProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("GROQ_API_KEY"),
            model=os.getenv("GROQ_MODEL"),
            base_url="https://api.groq.com/openai/v1"
        )


class CerebrasProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("CEREBRAS_API_KEY"),
            model=os.getenv("CEREBRAS_MODEL"),
            base_url="https://api.cerebras.ai/v1"
        )


class TogetherProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("TOGETHER_API_KEY"),
            model=os.getenv("TOGETHER_MODEL"),
            base_url="https://api.together.xyz/v1"
        )


class DeepSeekProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            model=os.getenv("DEEPSEEK_MODEL"),
            base_url="https://api.deepseek.com"
        )


class MistralProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("MISTRAL_API_KEY"),
            model=os.getenv("MISTRAL_MODEL"),
            base_url="https://api.mistral.ai/v1"
        )


class XAIProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("XAI_API_KEY"),
            model=os.getenv("XAI_MODEL"),
            base_url="https://api.x.ai/v1"
        )


class PerplexityProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("PERPLEXITY_API_KEY"),
            model=os.getenv("PERPLEXITY_MODEL"),
            base_url="https://api.perplexity.ai"
        )


class SambaNovaProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("SAMBANOVA_API_KEY"),
            model=os.getenv("SAMBANOVA_MODEL"),
            base_url="https://api.sambanova.ai/v1"
        )


class FireworksProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("FIREWORKS_API_KEY"),
            model=os.getenv("FIREWORKS_MODEL"),
            base_url="https://api.fireworks.ai/inference/v1"
        )


# All transports are initialized lazily, so manual review works without credentials.
import json
import logging
import re
import time
import httpx
from pydantic import ValidationError

logger = logging.getLogger(__name__)

_ENDPOINTS = {
    'openai': 'https://api.openai.com/v1', 'groq': 'https://api.groq.com/openai/v1',
    'openrouter': 'https://openrouter.ai/api/v1', 'together': 'https://api.together.xyz/v1',
    'deepseek': 'https://api.deepseek.com/v1', 'mistral': 'https://api.mistral.ai/v1',
    'gemini': 'https://generativelanguage.googleapis.com/v1beta/openai',
    'ollama': 'http://localhost:11434/v1', 'cerebras': 'https://api.cerebras.ai/v1',
    'xai': 'https://api.x.ai/v1', 'perplexity': 'https://api.perplexity.ai',
    'sambanova': 'https://api.sambanova.ai/v1', 'fireworks': 'https://api.fireworks.ai/inference/v1',
}


class CompatibleProvider:
    def __init__(self, model, key, url, timeout):
        self.model, self.key, self.url, self.timeout = model, key, url.rstrip('/'), timeout

    def complete(self, messages, *, json_mode=False, model=None, retry_short=True, timeout=None):
        payload = {'model': model or self.model, 'messages': messages}
        if json_mode:
            payload['response_format'] = {'type': 'json_object'}
        try:
            with httpx.Client(timeout=self.timeout if timeout is None else min(self.timeout, timeout)) as client:
                for attempt in range(2 if retry_short else 1):
                    response = client.post(self.url + '/chat/completions', json=payload,
                        headers={'Authorization': f'Bearer {self.key}'})
                    # One short, provider-directed retry; do not block uploads for long
                    # rate-limit windows, or retry invalid credentials/requests.
                    try:
                        delay = float(response.headers.get('Retry-After', 'nan'))
                    except ValueError:
                        delay = float('nan')
                    if retry_short and attempt == 0 and response.status_code in (429, 502, 503, 504) and 0 <= delay <= 4:
                        time.sleep(delay)
                        continue
                    response.raise_for_status()
                    break
            choice = response.json()['choices'][0]
            if choice.get('finish_reason') == 'length':
                raise AIInvalidResponse('Provider output was truncated.')
            content = choice['message']['content']
            if not isinstance(content, str) or not content.strip():
                raise AIInvalidResponse('Empty model response.')
            return content
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            try:
                code = exc.response.json().get('error', {}).get('code')
            except (ValueError, AttributeError, TypeError):
                code = None
            # Never log the response body: it can contain lecture text or generated answers.
            safe_code = code if isinstance(code, str) and re.fullmatch(r'[a-zA-Z0-9_]{1,64}', code) else 'unknown'
            logger.warning('AI request rejected: status=%s code=%s', status, safe_code)
            if json_mode and status == 400 and code == 'json_validate_failed':
                raise AIInvalidResponse('Provider rejected generated JSON.') from exc
            try:
                retry_after = float(exc.response.headers.get('Retry-After', '0'))
                if not 0 < retry_after < 7*86400:
                    retry_after = None
            except ValueError:
                retry_after = None
            raise AIProviderError('Provider request failed.', status=status, retry_after=retry_after) from exc
        except httpx.RequestError as exc:
            logger.warning('AI transport failed: %s', type(exc).__name__)
            raise AIProviderError('Provider request failed.') from exc
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise AIInvalidResponse('Unexpected provider response.') from exc

    def generate(self, schema, system_prompt, user_prompt):
        messages = [{'role': 'system', 'content': system_prompt + '\nReturn only a JSON object matching this schema:\n' + json.dumps(schema.model_json_schema())},
                    {'role': 'user', 'content': user_prompt}]
        try:
            text = self.complete(messages, json_mode=True)
            return schema.model_validate_json(text)
        except (AIInvalidResponse, ValidationError):
            # Some compatible providers reject malformed JSON before returning content.
            # Retry without provider-side JSON enforcement; local schema validation
            # and all source-evidence checks still apply before anything is saved.
            logger.info('Retrying structured generation with local JSON validation.')
            fallback = [dict(m) for m in messages]
            fallback[0]['content'] += '\nUse valid JSON syntax, double-quoted keys and strings, escaped newlines, and no commentary or Markdown.'
            text = self.complete(fallback, json_mode=False).strip()
            fenced = re.fullmatch(r'```(?:json)?\s*(.*?)\s*```', text, re.DOTALL | re.IGNORECASE)
            if fenced:
                text = fenced.group(1)
            try:
                return schema.model_validate_json(text)
            except ValidationError as exc:
                raise AIInvalidResponse('Invalid structured response.') from exc


def get_provider():
    name = os.getenv('AI_PROVIDER', 'openai').strip().lower()
    model = os.getenv('AI_MODEL', '').strip()
    key = os.getenv('AI_API_KEY', '').strip() or os.getenv(f'{name.upper()}_API_KEY', '').strip()
    url = os.getenv('AI_BASE_URL', '').strip() or _ENDPOINTS.get(name, '')
    if name == 'ollama':
        key = key or 'ollama'
    if not model or not key or not url or os.getenv('AI_TRANSPORT', 'compatible') != 'compatible':
        raise AIConfigurationError('Configure a compatible AI provider, model and API key.')
    try:
        timeout = float(os.getenv('AI_REQUEST_TIMEOUT', '90'))
        if not 1 <= timeout <= 180:
            raise ValueError()
    except ValueError as exc:
        raise AIConfigurationError('AI_REQUEST_TIMEOUT must be between 1 and 180.') from exc
    return CompatibleProvider(model, key, url, timeout)
