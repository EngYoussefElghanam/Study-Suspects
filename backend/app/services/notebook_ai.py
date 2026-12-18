"""Compact lecture prompts and safe, stage-specific diagnostics."""
import json
import logging
import re
import time
from types import SimpleNamespace

from app.ai.providers import AIConfigurationError, AIInvalidResponse, AIProviderError, PooledGroqProvider
from app.services.study_text import body_text, clean_source_text
from app.services.math_quality import suspect_math_transcription

log = logging.getLogger(__name__)


def catalog(rows, limit=48):
    """Use contiguous bundles for long documents. Keep all underlying IDs."""
    if len(rows) <= limit:
        return rows, [[p] for p in rows]
    groups = [rows[i*len(rows)//limit:(i+1)*len(rows)//limit] for i in range(limit)]
    units = []
    for group in groups:
        fragments = [body_text(clean_source_text(p.text_content))[:max(24, 300//len(group))]
                     for p in group]
        units.append(SimpleNamespace(page_number=group[0].page_number,
            text_content=' … '.join(fragments),
            uncertain=any(suspect_math_transcription(p.text_content) for p in group)))
    return units, groups


def options(provider, stage):
    # Inline the schema to avoid provider-specific reference resolution.
    opts = dict(retry_short=False, timeout=50)
    if not isinstance(provider, PooledGroqProvider):
        return opts
    if provider.model not in ('openai/gpt-oss-20b', 'openai/gpt-oss-120b', 'qwen/qwen3.8-27b'):
        return dict(opts, json_mode=True)

    def obj(fields):
        return dict(type='object', properties=fields, required=list(fields), additionalProperties=False)

    ids = dict(type='array', items=dict(type='integer'))
    mapping = stage == 'map'
    fields = {'title': {'type':'string'}, 'source_ids' if mapping else 'topic_ids': ids}
    root = {'topics' if mapping else 'groups': dict(type='array', items=obj(fields))}
    if not mapping:
        root['discarded_topic_ids'] = ids
        root['source_only_topic_ids'] = ids
    opts['response_schema'] = dict(name='lecture_' + stage, strict=True, schema=obj(root))
    return opts


def complete_json(provider, messages, stage):
    """Recover malformed lecture-plan JSON, not quota or permission failures.

    Healthy uploads still use exactly two generations. Retry only on invalid
    structure, with a single shared deadline for each stage.
    """
    initial = options(provider, stage)
    pooled = isinstance(provider, PooledGroqProvider)
    deadline = time.monotonic() + min(50, getattr(provider, 'timeout', 50))
    expected = 'topics' if stage == 'map' else 'groups'
    for attempt in range(2 if pooled else 1):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        opts = dict(initial) if attempt == 0 else {'retry_short': False}
        if pooled:
            opts['timeout'] = remaining
        retry_messages = messages if attempt == 0 else [
            {**messages[0], 'content': messages[0]['content'] +
             '\nThe previous response was not usable JSON. Return only one complete JSON object with the required arrays and valid IDs.'},
            *messages[1:]]
        try:
            text = provider.complete(retry_messages, **opts).strip()
            fenced = re.fullmatch(r'```(?:json)?\s*(.*?)\s*```', text, re.S | re.I)
            result = json.loads(fenced.group(1) if fenced else text)
            if not isinstance(result, dict) or not isinstance(result.get(expected), list):
                raise AIInvalidResponse('Notebook response missing required array.')
            return result
        except AIProviderError as exc:
            if not (pooled and attempt == 0 and exc.status == 400 and 'response_schema' in initial):
                raise
        except (AIInvalidResponse, json.JSONDecodeError):
            if not pooled or attempt:
                raise
        log.warning('Notebook stage=%s recovering invalid format', stage)
    raise AIInvalidResponse('Notebook response failed recovery.')


def issue(job, stage, exc):
    if isinstance(exc, AIConfigurationError):
        reason = 'configuration'
    elif isinstance(exc, AIProviderError):
        reason = {401:'credentials', 403:'access', 404:'model', 429:'busy',
                  400:'request', 413:'size'}.get(exc.status, 'unavailable')
    elif isinstance(exc, json.JSONDecodeError):
        reason = 'json'
    elif isinstance(exc, AIInvalidResponse) and type(exc) is AIInvalidResponse:
        reason = 'incomplete'
    else:
        reason = 'validation'
    job[stage + '_issue'] = reason
    log.warning('Notebook stage=%s issue=%s status=%s', stage, reason, getattr(exc, 'status', None))
