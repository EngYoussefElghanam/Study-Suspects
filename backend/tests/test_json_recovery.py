import json
import httpx
import pytest
from app.ai import interface
from app.ai.providers import CompatibleProvider, AIProviderError, AIInvalidResponse


def install_transport(monkeypatch, responses):
    requests = []
    real_client = httpx.Client
    def handler(request):
        requests.append(json.loads(request.content))
        status, data = responses.pop(0)
        return httpx.Response(status, json=data)
    monkeypatch.setattr(httpx, 'Client', lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw))
    provider = CompatibleProvider('test', 'dummy', 'https://example.invalid/v1', 10)
    monkeypatch.setattr(interface, 'get_provider', lambda: provider)
    return requests


def rejection():
    return (400, {'error': {'code': 'json_validate_failed', 'failed_generation': 'private lecture'}})


def answer(quote='A TCP SYN consumes a sequence number', fenced=False):
    content = json.dumps({'concepts': [{'title': 'TCP SYN', 'summary': 'SYN consumes a sequence number.', 'evidence': [{'passage_id': 'p-1', 'quote': quote}]}]})
    if fenced:
        content = '```json\n' + content + '\n```'
    return (200, {'choices': [{'message': {'content': content}}]})


def test_groq_json_failure_recovers(monkeypatch, sample_passages, caplog):
    calls = install_transport(monkeypatch, [rejection(), answer(fenced=True)])
    result = interface.extract_concepts(sample_passages)
    assert result.concepts[0].page_numbers == [4]
    assert calls[0]['response_format'] == {'type': 'json_object'}
    assert 'response_format' not in calls[1]
    assert 'private lecture' not in caplog.text


def test_recovery_still_requires_real_evidence(monkeypatch, sample_passages):
    bad = answer('A made-up quote not present anywhere')
    calls = install_transport(monkeypatch, [rejection(), bad, rejection(), bad])
    with pytest.raises(AIInvalidResponse):
        interface.extract_concepts(sample_passages, resilient=False)
    assert len(calls) == 4
    for call in calls:
        assert json.loads(call['messages'][1]['content'])['passages']


@pytest.mark.parametrize('status', [401, 429])
def test_other_http_errors_are_not_json_retried(monkeypatch, sample_passages, status):
    calls = install_transport(monkeypatch, [(status, {'error': {'code': 'other'}})])
    with pytest.raises(AIProviderError):
        interface.extract_concepts(sample_passages)
    assert len(calls) == 1


def test_malformed_fallback_retries(monkeypatch, sample_passages):
    calls = install_transport(monkeypatch, [rejection(), (200, {'choices': [{'message': {'content': 'not JSON'}}]}), answer()])
    assert interface.extract_concepts(sample_passages).concepts
    assert len(calls) == 3


def test_short_rate_limit_retry(monkeypatch):
    requests=[]
    real_client=httpx.Client
    def handler(request):
        requests.append(request)
        if len(requests)==1:
            return httpx.Response(429,headers={'Retry-After':'0'},json={'error':{'code':'rate_limit_exceeded'}})
        return httpx.Response(*answer()[:1],json=answer()[1])
    monkeypatch.setattr(httpx,'Client',lambda **kw:real_client(transport=httpx.MockTransport(handler),**kw))
    provider=CompatibleProvider('test','dummy','https://example.invalid/v1',10)
    assert provider.complete([{'role':'user','content':'Test'}])
    assert len(requests)==2
