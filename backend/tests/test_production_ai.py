"""Offline checks for production credential rotation and notebook review."""
import json
from types import SimpleNamespace

import httpx
import pytest

from app.ai import providers as ai
from app.services import lecture_pipeline as pipeline


@pytest.fixture
def groq(monkeypatch):
    monkeypatch.setenv('AI_PROVIDER', 'groq')
    monkeypatch.setenv('AI_MODEL', 'test-model')
    monkeypatch.setenv('AI_TRANSPORT', 'compatible')
    monkeypatch.setenv('AI_BASE_URL', '')
    monkeypatch.delenv('AI_API_KEY', raising=False)
    monkeypatch.setenv('GROQ_API_KEY', 'key-one')
    monkeypatch.setenv('GROQ_API_KEYS', 'key-two, key-one\nkey-three')
    ai._groq_pool.cache_clear()
    yield
    ai._groq_pool.cache_clear()


def transport(monkeypatch, handler):
    original = httpx.Client
    monkeypatch.setattr(httpx, 'Client', lambda **kw: original(transport=httpx.MockTransport(handler), **kw))


def answer():
    return httpx.Response(200, json={'choices': [{'message': {'content': 'OK'}, 'finish_reason': 'stop'}]})


def test_round_robin_shared_between_provider_instances(groq, monkeypatch):
    used = []
    def handler(req):
        used.append(req.headers['Authorization'])
        return answer()
    transport(monkeypatch, handler)
    for _ in range(4):
        assert ai.get_provider().complete([]) == 'OK'
    assert used == ['Bearer key-one', 'Bearer key-two', 'Bearer key-three', 'Bearer key-one']


def test_revoked_key_is_disabled_and_failover_is_bounded(groq, monkeypatch, caplog):
    used = []
    def handler(req):
        auth = req.headers['Authorization']
        used.append(auth)
        return httpx.Response(401, json={'error': {'message': 'private key-one'}}) if auth.endswith('key-one') else answer()
    transport(monkeypatch, handler)
    assert ai.get_provider().complete([], retry_short=False) == 'OK'
    assert ai.get_provider().complete([]) == 'OK'
    assert ai.get_provider().complete([]) == 'OK'
    assert used == ['Bearer key-one', 'Bearer key-two', 'Bearer key-three', 'Bearer key-two']
    assert 'key-one' not in caplog.text


def test_rate_limit_stops_all_keys_and_resumes_after_wait(groq, monkeypatch):
    used = []
    now = [100.]
    monkeypatch.setattr(ai.time, 'monotonic', lambda: now[0])
    def handler(req):
        used.append(req.headers['Authorization'])
        if len(used)==1:
            return httpx.Response(429, headers={'Retry-After':'30'}, json={'error': {'code': 'rate_limit_exceeded'}})
        return answer()
    transport(monkeypatch, handler)
    for _ in range(2):
        with pytest.raises(ai.AIProviderError) as error:
            ai.get_provider().complete([])
        assert error.value.status == 429 and error.value.retry_after == 30
    assert used == ['Bearer key-one']
    now[0] += 31
    assert ai.get_provider().complete([]) == 'OK'
    assert used[-1] == 'Bearer key-two'


@pytest.mark.parametrize('status', [400, 403, 404, 413])
def test_does_not_replay_noncredential_errors(groq, monkeypatch, status):
    used = []
    def handler(req):
        used.append(req)
        return httpx.Response(status, json={'error': {}})
    transport(monkeypatch, handler)
    with pytest.raises(ai.AIProviderError) as error:
        ai.get_provider().complete([])
    assert error.value.status == status and len(used) == 1


def test_pool_only_configuration_and_model_alias(groq, monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY')
    monkeypatch.delenv('AI_MODEL')
    monkeypatch.setenv('GROQ_MODEL', 'alias')
    p = ai.get_provider()
    assert p.model == 'alias' and p.pool.keys == ('key-two','key-one','key-three')
    monkeypatch.setenv('AI_BASE_URL', 'https://not-groq.invalid')
    with pytest.raises(ai.AIConfigurationError):
        ai.get_provider()


def row(i, text):
    return SimpleNamespace(id=str(i), page_number=i, text_content=text)


class Model:
    def __init__(self, response):
        self.response = response
        self.calls = []
    def complete(self, messages, **kwargs):
        self.calls.append(json.loads(messages[-1]['content']))
        assert kwargs['retry_short'] is False
        if len(self.calls) == 1:
            return json.dumps({'topics': [
                {'title': 'Unclear heading', 'source_ids': [1]},
                {'title': 'BFS traversal', 'source_ids': [1]},
                {'title': 'DFS traversal', 'source_ids': [2]}]})
        if isinstance(self.response, Exception):
            raise self.response
        return json.dumps(self.response)


@pytest.mark.parametrize('response,outcome', [
    ({'groups':[{'title':'Breadth-first search','topic_ids':[2]}, {'title':'Depth-first search','topic_ids':[3]}], 'discarded_topic_ids':[1]}, 'reviewed'),
    ({'groups':[{'title':'BFS queue','topic_ids':[1,2]}, {'title':'DFS stack','topic_ids':[3]}]}, 'reviewed'),
    ({'groups':[{'title':'BFS queue','topic_ids':[1,2]}], 'discarded_topic_ids':[3]}, 'fallback'),
    ({'groups':[{'title':'BFS queue','topic_ids':[1,2]}, {'title':'<div></div>','topic_ids':[3]}]}, 'fallback'),
    ({'groups':[{'title':'BFS queue','topic_ids':[1,2]}, {'title':'DFS stack','topic_ids':[999]}]}, 'fallback'),
    ({'groups':[{'title':'BFS queue','topic_ids':[1,2,2]}, {'title':'DFS stack','topic_ids':[3]}]}, 'fallback'),
    (ai.AIProviderError('quota', status=429), 'fallback'),
    ('invalid output', 'fallback'),
])
def test_review_preserves_evidence_and_uses_two_calls_at_most(response, outcome):
    rows = [row(1, 'BFS visits vertices in increasing distance using a queue.'),
            row(2, 'DFS explores deeply using a stack.')]
    job = pipeline.new_job([], 'local', single_call=True, quality_review=True)
    job['phase'] = 'map'
    provider = Model(response)
    saved = []
    add = lambda *args: saved.append(args)
    mapped = pipeline.advance(job, rows, None, None, add, provider)
    assert mapped['phase'] == 'review' and not saved and len(provider.calls) == 1
    reviewed = pipeline.advance(mapped, rows, None, None, add, provider)
    assert reviewed['phase'] == 'complete' and reviewed['review_result'] == outcome
    assert len(provider.calls) == 2 and len(saved) == (2 if outcome == 'reviewed' else 3)
    assert {p.id for _, _, passages in saved for p in passages} == {'1', '2'}
    assert pipeline.advance(reviewed, rows, None, None, add, provider) == reviewed
    assert len(provider.calls) == 2


def test_structured_lecture_is_mapped_semantically_before_review():
    rows = [row(1, '## BFS\nExplore the closest nodes first.')]
    job = pipeline.new_job([], 'local', single_call=True, quality_review=True)
    job['phase'] = 'map'
    class Reviewer:
        def complete(self, messages, **kwargs):
            payload = json.loads(messages[1]['content'])
            if 'sources' in payload:
                assert 'BFS' in payload['sources'][0]['excerpt']
                return '{"topics":[{"title":"BFS traversal","source_ids":[1]}]}'
            assert 'topics' in payload
            return '{"groups":[{"title":"BFS fundamentals","topic_ids":[1]}]}'
    saved=[]
    mapped = pipeline.advance(job, rows, None, None, lambda *a: saved.append(a), Reviewer())
    assert mapped['phase']=='review' and not saved
    result = pipeline.advance(mapped, rows, None, None, lambda *a: saved.append(a), Reviewer())
    assert result['review_result']=='reviewed' and saved[0][0]=='BFS fundamentals'


def test_local_bypass_never_calls_provider():
    job = pipeline.new_job([], 'local', single_call=True, quality_review=True)
    job['phase'] = 'map'
    rows = [row(1, 'BFS visits nodes according to their distance.')]
    class Never:
        def complete(self, *_a, **_kw):
            pytest.fail('Local bypass must not call the provider')
    result = pipeline.advance(job, rows, None, None, lambda *_: None, Never(), local_topics=True)
    assert result['phase']=='complete' and result['review_result']=='skipped'


def test_metadata_and_generic_headings_never_become_concepts_when_ai_fails():
    from app.services.study_text import section_chunks
    pages = [
        'CS 161 (University, Winter 2026)\nLecture 13\n\nAdapted from prior lecture notes.\n\n'
        '## Dynamic Programming\n\n1\nOverview\n\nDynamic programming uses overlapping subproblems.',
        '2\nLongest Common Subsequence\n\nLCS finds the longest shared subsequence.\n\n'
        '2.1\nOptimal Substructure\n\nSolve the problem over prefixes.',
        'The recurrence compares the two preceding states.\n\nAlgorithm 1: lenLCS(X,Y)\nFill the table.',
        '3\nKnapsack\n\nMaximize value within a capacity.',
    ]
    rows = []
    for page, source in enumerate(pages, 1):
        for part in section_chunks(source):
            rows.append(SimpleNamespace(id=str(len(rows)), page_number=page, text_content=part))
    calls = []
    class Offline:
        def complete(self, *_a, **_kw):
            calls.append(1)
            raise ai.AIProviderError('offline')
    job = pipeline.new_job([], 'local', single_call=True, quality_review=True)
    job['phase'] = 'map'
    saved = []
    add = lambda *args: saved.append(args)
    mapped = pipeline.advance(job, rows, None, None, add, Offline())
    result = pipeline.advance(mapped, rows, None, None, add, Offline())
    assert result['phase'] == 'complete' and len(calls) == 2
    titles = [title for title, _, _ in saved]
    assert titles == ['Dynamic Programming', 'Longest Common Subsequence',
                      'Longest Common Subsequence — Optimal Substructure', 'Knapsack']
    assert {p.page_number for p in saved[2][2]} == {2, 3}
    assert 'Algorithm 1' in saved[2][1]


@pytest.mark.parametrize('bad_title', ['Lecture 13','1 Overview','Introduction','Lecture material — page 1','Lecture 13 — Overview'])
def test_bad_ai_title_and_bad_review_are_never_published(bad_title):
    rows = [row(1, 'A detailed explanation of some technical subject without an explicit section heading.')]
    job = pipeline.new_job([], 'local', single_call=True, quality_review=True)
    job['phase'] = 'map'
    class Unhelpful:
        def complete(self, messages, **kwargs):
            if 'sources' in json.loads(messages[1]['content']):
                return json.dumps({'topics':[{'title':bad_title,'source_ids':[1]}]})
            return json.dumps({'groups':[{'title':bad_title,'topic_ids':[1]}]})
    saved = []
    mapped = pipeline.advance(job, rows, None, None, lambda *a: saved.append(a), Unhelpful())
    result = pipeline.advance(mapped, rows, None, None, lambda *a: saved.append(a), Unhelpful())
    assert result['phase'] == 'complete' and not saved
    assert result['unmapped_ids'] == ['1']



@pytest.mark.parametrize('count', [4, 12, 16])
def test_all_credentials_are_tried_until_last_succeeds(groq, monkeypatch, count):
    monkeypatch.delenv('GROQ_API_KEY')
    keys = [f'test-secret-{i}' for i in range(count)]
    monkeypatch.setenv('GROQ_API_KEYS', ','.join(keys))
    used = []
    def handler(req):
        key = req.headers['Authorization']
        used.append(key)
        return answer() if key.endswith('-' + str(count - 1)) else httpx.Response(401)
    transport(monkeypatch, handler)
    assert ai.get_provider().complete([], retry_short=False) == 'OK'
    assert used == ['Bearer ' + key for key in keys]
    assert ai.get_provider().complete([]) == 'OK'
    assert used[-1] == 'Bearer ' + keys[-1]


def test_all_invalid_keys_are_disabled(groq, monkeypatch):
    keys = [f'bad-{i}' for i in range(12)]
    monkeypatch.delenv('GROQ_API_KEY')
    monkeypatch.setenv('GROQ_API_KEYS', ' '.join(keys))
    used = []
    def handler(req):
        used.append(req.headers['Authorization'])
        return httpx.Response(401)
    transport(monkeypatch, handler)
    for _ in range(2):
        with pytest.raises(ai.AIProviderError) as error:
            ai.get_provider().complete([])
        assert error.value.status == 401
    assert len(used) == 12


@pytest.mark.parametrize('status', [500, 502, 503, 504])
def test_transient_server_error_recovers_on_same_key(groq, monkeypatch, status):
    used = []
    monkeypatch.setattr(ai.time, 'sleep', lambda _: None)
    def handler(req):
        used.append(req.headers['Authorization'])
        return httpx.Response(status) if len(used) == 1 else answer()
    transport(monkeypatch, handler)
    assert ai.get_provider().complete([], retry_short=False) == 'OK'
    assert used == ['Bearer key-one', 'Bearer key-one']


def test_transient_error_retry_is_bounded(groq, monkeypatch):
    used = []
    monkeypatch.setattr(ai.time, 'sleep', lambda _: None)
    def handler(req):
        used.append(req.headers['Authorization'])
        return httpx.Response(503)
    transport(monkeypatch, handler)
    with pytest.raises(ai.AIProviderError):
        ai.get_provider().complete([])
    assert used == ['Bearer key-one', 'Bearer key-one']


def test_read_timeout_does_not_replay_ambiguous_request(groq, monkeypatch):
    used = []
    def handler(req):
        used.append(req.headers['Authorization'])
        raise httpx.ReadTimeout('unknown result', request=req)
    transport(monkeypatch, handler)
    with pytest.raises(ai.AIProviderError):
        ai.get_provider().complete([])
    assert len(used) == 1


def test_connect_failure_recovers(groq, monkeypatch):
    used = []
    monkeypatch.setattr(ai.time, 'sleep', lambda _: None)
    def handler(req):
        used.append(req.headers['Authorization'])
        if len(used) == 1:
            raise httpx.ConnectError('not connected', request=req)
        return answer()
    transport(monkeypatch, handler)
    assert ai.get_provider().complete([]) == 'OK'
    assert used == ['Bearer key-one', 'Bearer key-one']


def test_both_legacy_credentials_and_list_are_included(groq, monkeypatch):
    monkeypatch.setenv('AI_API_KEY', 'extra-key')
    assert ai.get_provider().pool.keys == ('extra-key', 'key-one', 'key-two', 'key-three')
