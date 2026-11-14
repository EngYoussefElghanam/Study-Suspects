"""Provider wiring, strict local Pydantic validation and error isolation."""
import json
import pytest
import httpx
from app.ai.providers import (
    get_provider, CompatibleProvider, AIConfigurationError, AIInvalidResponse,
    AIProviderError,
)
from app.ai.schemas import SuspectDialogueResponse


@pytest.mark.parametrize('provider,key', [('openai','OPENAI_API_KEY'), ('groq','GROQ_API_KEY'),
                                           ('gemini','GEMINI_API_KEY'), ('openrouter','OPENROUTER_API_KEY')])
def test_provider_switch_without_code_changes(monkeypatch, provider, key):
    monkeypatch.setenv('AI_TRANSPORT', 'compatible')
    monkeypatch.setenv('AI_PROVIDER', provider)
    monkeypatch.setenv('AI_MODEL', 'an-example-model')
    monkeypatch.delenv('AI_API_KEY', raising=False)
    monkeypatch.setenv(key, 'sample-test-key')
    instance = get_provider()
    assert isinstance(instance, CompatibleProvider)
    assert instance.model == 'an-example-model'
    assert instance.api_key == 'sample-test-key'
    assert instance.base_url.startswith('https://')


def test_no_model_is_a_clean_config_error(monkeypatch):
    monkeypatch.delenv('AI_MODEL', raising=False)
    with pytest.raises(AIConfigurationError, match='AI_MODEL'):
        get_provider()


def test_json_validated_locally_not_in_provider(monkeypatch):
    def mock_post(url, **kwargs):
        assert url == 'https://example.test/v1/chat/completions'
        assert kwargs['json']['model'] == 'another-model'
        assert 'JSON Schema' in kwargs['json']['messages'][0]['content']
        return httpx.Response(200, json={'choices':[{'message':{'content':json.dumps({
            'suspect_a_reply':'One', 'suspect_b_reply':'Two', 'cited_pages':[4],
        })}}]}, request=httpx.Request('POST',url))
    monkeypatch.setattr(httpx, 'post', mock_post)
    provider = CompatibleProvider(model='another-model', base_url='https://example.test/v1', api_key='dummy')
    result = provider.generate(SuspectDialogueResponse, 'System', 'User')
    assert result.cited_pages == [4]


def test_invalid_json_is_rejected(monkeypatch):
    monkeypatch.setattr(httpx, 'post', lambda url, **kwargs: httpx.Response(
        200, json={'choices':[{'message':{'content':'{"cited_pages": [4]}'}}]},
        request=httpx.Request('POST',url)))
    with pytest.raises(AIInvalidResponse):
        CompatibleProvider('x', 'https://example.test/v1', 'key').generate(SuspectDialogueResponse, 'a', 'b')


def test_provider_failure_is_generic(monkeypatch):
    monkeypatch.setattr(httpx, 'post', lambda url, **kwargs: httpx.Response(
        429, json={'error':'provider secret details'}, request=httpx.Request('POST',url)))
    with pytest.raises(AIProviderError, match='selected AI provider'):
        CompatibleProvider('x', 'https://example.test/v1', 'key').generate(SuspectDialogueResponse, 'a', 'b')
