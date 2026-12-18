
import os


# =========================
# AI Exceptions
# =========================

class AIConfigurationError(Exception):
    """Raised when the AI provider configuration is missing or invalid."""
    pass


class AIProviderError(Exception):
    """Raised when the AI provider request fails; no private response content."""
    def __init__(self, message, *, status=None, retry_after=None, connect_failure=False):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after
        self.connect_failure = connect_failure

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
from functools import lru_cache
from threading import Lock
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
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


class GenerationBudget:
    """Shared number of generation attempts across nested operations."""
    def __init__(self, attempts):
        self.remaining = attempts

    def consume(self):
        if self.remaining <= 0:
            return False
        self.remaining -= 1
        return True


class CompatibleProvider:
    def __init__(self, model, key, url, timeout):
        self.model, self.key, self.url, self.timeout = model, key, url.rstrip('/'), timeout

    def complete(self, messages, *, json_mode=False, model=None, retry_short=True, timeout=None, response_schema=None):
        payload = {'model': model or self.model, 'messages': messages}
        if response_schema is not None:
            payload['response_format'] = {'type': 'json_schema', 'json_schema': response_schema}
        elif json_mode:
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
            if (json_mode or response_schema is not None) and status in (400, 422) and code == 'json_validate_failed':
                raise AIInvalidResponse('Provider rejected generated JSON.') from exc
            retry_after = _retry_after(exc.response.headers.get('Retry-After'))
            raise AIProviderError('Provider request failed.', status=status, retry_after=retry_after) from exc
        except httpx.RequestError as exc:
            logger.warning('AI transport failed: %s', type(exc).__name__)
            raise AIProviderError('Provider request failed.', connect_failure=isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout))) from exc
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise AIInvalidResponse('Unexpected provider response.') from exc

    def generate_checked(self, schema, system_prompt, user_prompt, check, *, max_attempts=3, deadline=None, budget=None):
        """One shared recovery budget for syntax, schema and evidence checks.

        Strict output constrains shape, not truth. Never save unvalidated output.
        Only retry definitive invalid generations; do not replay quota, network
        or authorization failures here. The existing credential pool handles 401.
        """
        from app.ai.validation import UngroundedGeneration

        shape = schema.model_json_schema()
        strict_supported = (self.url == _ENDPOINTS['groq'] and self.model in {
            'openai/gpt-oss-20b', 'openai/gpt-oss-120b', 'qwen/qwen3.8-27b',
        })
        # RoundSetup, SuspectDialogueResponse and AssessmentResult have flat,
        # required properties and forbid extra keys. Keep local validators too.
        strict_format = {'name': schema.__name__, 'strict': True, 'schema': shape}
        modes = ('strict', 'json', 'plain') if strict_supported else ('json', 'plain', 'json')
        # Keep one finite operation budget rather than a full timeout per retry.
        deadline = min(deadline if deadline is not None else float("inf"), time.monotonic() + self.timeout)
        prompt = system_prompt + '\nReturn only a JSON object matching this schema:\n' + json.dumps(shape)
        correction = ''
        for attempt, mode in enumerate(modes[:max_attempts], 1):
            remaining = deadline - time.monotonic()
            if remaining <= 0 or (budget is not None and not budget.consume()):
                break
            messages = [{'role': 'system', 'content': prompt + correction},
                        {'role': 'user', 'content': user_prompt}]
            options = {'json_mode': mode == 'json', 'retry_short': False,
                       'timeout': remaining}
            if mode == 'strict':
                options['response_schema'] = strict_format
            try:
                text = self.complete(messages, **options).strip()
                fenced = re.fullmatch(r'```(?:json)?\s*(.*?)\s*```', text, re.S | re.I)
                result = schema.model_validate_json(fenced.group(1) if fenced else text, strict=True)
                if any(isinstance(value, str) and not value.strip()
                       for value in result.model_dump().values()):
                    raise AIInvalidResponse('Missing meaningful text.')
                return check(result)
            except AIProviderError as exc:
                # Some deployments reject JSON Schema even for supported models.
                # A definitive 400 can fall back once; never bypass rate limits.
                if mode != 'strict' or exc.status != 400:
                    raise
                reason = 'schema_format_rejected'
            except (AIInvalidResponse, ValidationError, UngroundedGeneration) as exc:
                reason = type(exc).__name__
            logger.warning('AI recovery: operation=%s attempt=%s reason=%s',
                           schema.__name__, attempt, reason)
            correction = (
                '\nPrevious generation was rejected. Return a complete JSON object '
                'with every required field, correct types, no extra fields and no Markdown. '
                'Follow the original operation and schema; do not add extra fields. '
                + ({
                    'RoundDraft': 'Select a valid evidence_id and choose a simpler principle supported by that excerpt. Exactly one claim must be incorrect.',
                    'RoundSetup': 'Copy exact evidence and choose a simpler supported principle. Exactly one claim must be incorrect.',
                    'RoundAccuracyReview': 'Independently review the SAME proposed case; report its actual verdict, including negative verdicts.',
                    'AssessmentResult': 'Keep the original task and grading rubric unchanged.',
                }.get(schema.__name__, 'Use only supplied evidence and valid page numbers.'))
            )
        raise AIInvalidResponse('Model output failed validation after recovery.') from None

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



def _retry_after(value):
    if not value:
        return None
    try:
        delay = float(value)
    except ValueError:
        try:
            until = parsedate_to_datetime(value)
            if until.tzinfo is None:
                until = until.replace(tzinfo=timezone.utc)
            delay = (until - datetime.now(timezone.utc)).total_seconds()
        except (ValueError, TypeError, OverflowError):
            return None
    return delay if 0 < delay < 7 * 86400 else None


class GroqKeyPool:
    """Process-wide rotation of authorized credentials, not quota sharding.

    Only a definitive 401 invalidates a credential. A 429 opens a shared
    circuit for every credential. Never retry an ambiguous transport failure
    via another key (the original completion may already have been billed).
    """
    def __init__(self, keys):
        self.keys = keys
        self.lock = Lock()
        self.cursor = 0
        self.disabled = set()
        self.cooldown_until = 0.0

    def choose(self, attempted):
        with self.lock:
            remaining = self.cooldown_until - time.monotonic()
            if remaining > 0:
                raise AIProviderError('Groq rate limit cooldown.', status=429, retry_after=remaining)
            for _ in self.keys:
                index = self.cursor
                self.cursor = (self.cursor + 1) % len(self.keys)
                if index not in self.disabled and index not in attempted:
                    return index
            raise AIProviderError('No valid Groq credentials available.', status=401)

    def reject(self, index, error):
        with self.lock:
            if error.status == 401:
                self.disabled.add(index)
            elif error.status == 429:
                self.cooldown_until = max(self.cooldown_until,
                    time.monotonic() + (error.retry_after or 60))


_pool_init_lock = Lock()


@lru_cache(maxsize=8)
def _groq_pool(keys):
    return GroqKeyPool(keys)


class PooledGroqProvider(CompatibleProvider):
    def __init__(self, model, pool, url, timeout):
        super().__init__(model, None, url, timeout)
        self.pool = pool

    def complete(self, messages, *, json_mode=False, model=None, retry_short=True, timeout=None, response_schema=None):
        attempted = set()
        deadline = time.monotonic() + min(self.timeout, timeout if timeout is not None else self.timeout)
        # Try every configured credential on definitive authentication errors,
        # including when the caller disables generation retries. The deadline
        # and configured maximum of 16 keys bound this scan.
        transient_retry_used = False
        for _ in range(len(self.pool.keys)):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise AIProviderError('Provider request deadline exceeded.')
            index = self.pool.choose(attempted)
            attempted.add(index)
            client = CompatibleProvider(self.model, self.pool.keys[index], self.url, self.timeout)
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise AIProviderError('Provider request deadline exceeded.')
                # Respect a shared rate-limit cooldown even if another request
                # opened it after this request selected its key.
                with self.pool.lock:
                    cooldown = self.pool.cooldown_until - time.monotonic()
                    disabled = index in self.pool.disabled
                if cooldown > 0:
                    raise AIProviderError('Groq rate limit cooldown.', status=429, retry_after=cooldown)
                if disabled:
                    break
                try:
                    return client.complete(messages, json_mode=json_mode, model=model,
                        retry_short=False, timeout=remaining,
                        **({"response_schema": response_schema} if response_schema is not None else {}))
                except AIProviderError as exc:
                    self.pool.reject(index, exc)
                    if exc.status == 401:
                        logger.warning('Groq credential rejected; trying next configured credential (%s checked).', len(attempted))
                        break
                    # Explicit server errors or pre-request connection failures
                    # can recover with ONE short same-key retry. Never switch
                    # accounts to bypass throttling/access restrictions, or
                    # replay ambiguous read/write timeouts. This retry applies
                    # to all call paths, even when generation retries are off.
                    delay = exc.retry_after if exc.retry_after is not None else 0.5
                    if (transient_retry_used or
                            not (exc.status in (500, 502, 503, 504) or exc.connect_failure)
                            or delay > 2 or time.monotonic() + delay >= deadline):
                        raise
                    transient_retry_used = True
                    logger.warning('Groq temporary service failure; retrying once after a short wait.')
                    time.sleep(delay)
        raise AIProviderError('No valid Groq credentials available for this request.', status=401)


def get_provider():
    name = os.getenv('AI_PROVIDER', 'openai').strip().lower()
    model = os.getenv('AI_MODEL', '').strip() or os.getenv(f'{name.upper()}_MODEL', '').strip()
    key = os.getenv('AI_API_KEY', '').strip() or os.getenv(f'{name.upper()}_API_KEY', '').strip()
    url = os.getenv('AI_BASE_URL', '').strip() or _ENDPOINTS.get(name, '')
    keys = ()
    if name == 'groq':
        # A comma/newline-separated server secret; never expose it to the UI.
        configured = re.split(r'[,\s]+', os.getenv('GROQ_API_KEYS', '').strip())
        keys = tuple(dict.fromkeys(k for k in [key, os.getenv('GROQ_API_KEY', '').strip(), *configured] if k))
        if len(keys) > 16:
            raise AIConfigurationError('Configure at most 16 Groq credentials.')
        if keys:
            key = keys[0]
        if len(keys) > 1 and url.rstrip('/') != _ENDPOINTS['groq']:
            raise AIConfigurationError('Multiple Groq keys require the official Groq endpoint.')
    if name == 'ollama':
        key = key or 'ollama'
    if not model or not key or not url or os.getenv('AI_TRANSPORT', 'compatible').strip().lower() != 'compatible':
        raise AIConfigurationError('Configure a compatible AI provider, model and API key.')
    try:
        timeout = float(os.getenv('AI_REQUEST_TIMEOUT', '90'))
        if not 1 <= timeout <= 180:
            raise ValueError()
    except ValueError as exc:
        raise AIConfigurationError('AI_REQUEST_TIMEOUT must be between 1 and 180.') from exc
    if name == 'groq' and url.rstrip('/') == _ENDPOINTS['groq']:
        with _pool_init_lock:
            pool = _groq_pool(keys)
        return PooledGroqProvider(model, pool, url, timeout)
    return CompatibleProvider(model, key, url, timeout)
