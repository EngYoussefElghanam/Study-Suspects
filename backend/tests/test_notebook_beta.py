import json
import sys
from types import SimpleNamespace

import httpx
import pytest
from app import check_notebook
from app.ai import providers
from app.services import lecture_pipeline as p


def run(rows, provider):
    job = p.new_job([], 'local', single_call=True, quality_review=True)
    job['phase'] = 'map'
    saved = []
    for _ in range(2):
        job = p.advance(job, rows, None, None, lambda *a: saved.append(a), provider)
    return job, saved


def transport(monkeypatch):
    calls = []
    original = httpx.Client

    def handler(req):
        body = json.loads(req.content)
        calls.append(body)
        data = json.loads(body['messages'][1]['content'])
        assert len(body['messages'][1]['content'].encode()) <= p.SINGLE_CALL_CHARS
        assert body['response_format']['json_schema']['strict'] is True
        if 'sources' in data:
            result = {'topics': [{'title': 'Stack and queue operations',
                                  'source_ids': [x['id'] for x in data['sources']]}]}
        else:
            result = {'groups': [{'title': 'Stack and queue operations',
                                  'topic_ids': [x['id'] for x in data['topics']]}],
                      'discarded_topic_ids': []}
        return httpx.Response(200, json={'choices':[{'message':{'content':json.dumps(result)}}]})

    monkeypatch.setattr(httpx, 'Client', lambda **kw: original(transport=httpx.MockTransport(handler), **kw))
    return calls


def test_large_lecture_uses_both_structured_calls(monkeypatch):
    calls = transport(monkeypatch)
    provider = providers.PooledGroqProvider('openai/gpt-oss-20b', providers.GroqKeyPool(('test',)),
                                          'https://api.groq.com/openai/v1', 90)
    rows = [SimpleNamespace(id=str(i), page_number=1+i//3,
             text_content='## Queue operations\n' + 'Queue order is first in first out. ∑ '*12) for i in range(180)]
    job, saved = run(rows, provider)
    assert len(calls) == 2 and job['mapping_result'] == 'ai' and job['review_result'] == 'reviewed'
    assert job['bundled'] and {x.id for _,_,items in saved for x in items} == {x.id for x in rows}
    assert p.public_progress(job)['ai_provider'] == 'Groq'


@pytest.mark.parametrize('status,reason', [(401,'credentials'),(429,'busy'),(503,'unavailable'),(413,'size')])
def test_failure_reason_is_safe(status, reason):
    class Offline:
        def complete(self, *args, **kw):
            raise providers.AIProviderError('private data', status=status)
    job, saved = run([SimpleNamespace(id='p',page_number=1,
        text_content='## Queue operations\nQueues store elements in FIFO order.')], Offline())
    progress = p.public_progress(job)
    assert progress['map_issue'] == progress['review_issue'] == reason and saved
    assert 'private data' not in json.dumps(progress)


def test_live_check_uses_real_pipeline_with_synthetic_text(monkeypatch, capsys):
    calls = transport(monkeypatch)
    for k,v in dict(AI_MODE='live',AI_PROVIDER='groq',AI_TRANSPORT='compatible',AI_MODEL='openai/gpt-oss-20b',
                    AI_BASE_URL='',AI_API_KEY='super-private',CONCEPT_EXTRACTION_MODE='ai',PDF_EXTRACTION_MODE='smart',
                    LECTURE_SINGLE_CALL='true',LECTURE_QUALITY_REVIEW='true',APP_ENV='development').items():
        monkeypatch.setenv(k,v)
    monkeypatch.setattr(sys, 'argv', ['check_notebook','--live'])
    assert check_notebook.main() == 0 and len(calls) == 2
    assert 'super-private' not in capsys.readouterr().out


def test_rate_limit_waits_for_review_without_repeating_mapping():
    calls = []
    class Busy:
        def complete(self, *args, **kw):
            calls.append(1)
            raise providers.AIProviderError('busy', status=429, retry_after=4)
    job = p.new_job([], 'local', single_call=True, quality_review=True)
    job['phase'] = 'map'
    rows = [SimpleNamespace(id='p',page_number=1,text_content='## Queue operations\nQueues store elements in FIFO order.')]
    result = p.advance(job,rows,None,None,None,Busy())
    assert result['phase'] == 'review' and result['retry_at'] and result['error']
    assert calls == [1]


def test_notebook_structure_failure_recovers_in_same_stage(monkeypatch):
    calls = []
    original = httpx.Client
    def handler(req):
        body = json.loads(req.content)
        calls.append((req.headers['Authorization'], body))
        if len(calls) == 1 or len(calls) == 3:
            return httpx.Response(200, json={'choices': [{'message': {'content': 'not JSON'}}]})
        payload = json.loads(body['messages'][1]['content'])
        result = ({'topics':[{'title':'Queue operations','source_ids':[1]}]}
                if 'sources' in payload else
                {'groups':[{'title':'Queue operations','topic_ids':[1]}], 'discarded_topic_ids':[]})
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(result)}}]})
    monkeypatch.setattr(httpx, 'Client', lambda **kw: original(transport=httpx.MockTransport(handler), **kw))
    provider = providers.PooledGroqProvider('openai/gpt-oss-20b',
        providers.GroqKeyPool(('first', 'second')), 'https://api.groq.com/openai/v1', 10)
    rows = [SimpleNamespace(id='p', page_number=1, text_content='Queues use first-in first-out ordering.')]
    job, saved = run(rows, provider)
    assert job['mapping_result'] == 'ai' and job['review_result'] == 'reviewed' and saved
    assert [key for key, _ in calls] == ['Bearer first','Bearer second','Bearer first','Bearer second']
    assert 'response_format' not in calls[1][1] and 'response_format' not in calls[3][1]


def test_review_can_keep_unusable_fragments_in_source_preview():
    class Model:
        def complete(self, messages, **kw):
            data = json.loads(messages[1]['content'])
            if 'sources' in data:
                return json.dumps({'topics': [
                    {'title': 'Queue operations', 'source_ids': [1]},
                    {'title': 'Course logistics', 'source_ids': [2]}]})
            return json.dumps({'groups': [{'title': 'Queue operations', 'topic_ids': [1]}],
                               'discarded_topic_ids': [], 'source_only_topic_ids': [2]})
    rows = [SimpleNamespace(id='p1', page_number=1,
                            text_content='Queues store elements in first in first out order.'),
            SimpleNamespace(id='p2', page_number=2,
                            text_content='Next week we will discuss several new subjects.')]
    job, saved = run(rows, Model())
    assert job['phase'] == 'complete'
    assert job['review_result'] == 'partial'
    assert [title for title, _, _ in saved] == ['Queue operations']
    assert job['unmapped_ids'] == ['p2']
    assert job['mapped_ids'] == ['p1', 'p2']
